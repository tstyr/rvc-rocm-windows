import os
import sys
from multiprocessing import cpu_count
from pathlib import Path

import faiss
import numpy as np
from sklearn.cluster import MiniBatchKMeans

# Parse command line arguments
exp_dir = str(sys.argv[1])
index_algorithm = str(sys.argv[2])
force = "--force" in sys.argv[3:]

feature_dir = os.path.join(exp_dir, "extracted")
model_name = os.path.basename(exp_dir)

if not os.path.exists(feature_dir):
    print(
        f"Feature to generate index file not found at {feature_dir}. Did you run preprocessing and feature extraction steps?"
    )
    sys.exit(1)

index_filename_added = f"{model_name}.index"
index_filepath_added = os.path.join(exp_dir, index_filename_added)

if os.path.exists(index_filepath_added) and not force:
    print(f"Index file '{index_filepath_added}' already exists, skipping generation.")
    print(f"Index file for {model_name} generated successfully.")
else:
    npys = []
    print(f"Generating index for '{model_name}', this may take a while...")
    listdir_res = sorted(os.listdir(feature_dir))

    for name in listdir_res:
        file_path = os.path.join(feature_dir, name)
        if not name.endswith(".npy"):
            continue
        try:
            phone = np.load(file_path)
        except Exception as e:
            print(f"Warning: Could not load feature file {file_path}: {e}")
            continue
        if phone.size == 0:
            continue
        if phone.ndim == 1:
            phone = phone.reshape(1, -1)
        if phone.ndim != 2 or phone.shape[1] != 768 or not np.isfinite(phone).all():
            raise ValueError(f"Invalid RVC v2 features in {file_path}.")
        npys.append(phone)

    if not npys:
        print(
            f"Feature files in {feature_dir} could not be loaded correctly. Did you run preprocessing and feature extraction steps?"
        )
        sys.exit(1)

    big_npy = np.concatenate(npys, axis=0).astype(np.float32)

    big_npy_idx = np.arange(big_npy.shape[0])
    np.random.shuffle(big_npy_idx)
    big_npy = big_npy[big_npy_idx]

    n_vectors = int(big_npy.shape[0])
    if n_vectors == 0:
        print(
            f"Feature files in {feature_dir} contained no vectors. Did you run preprocessing and feature extraction steps?"
        )
        sys.exit(1)

    if n_vectors > 2e5 or index_algorithm == "KMeans":
        n_clusters = min(10000, n_vectors)
        if n_clusters < 1:
            print(f"Not enough feature vectors ({n_vectors}) to build an index.")
            sys.exit(1)
        if n_clusters < 10000:
            print(
                f"Small dataset ({n_vectors} vectors): reducing KMeans clusters to {n_clusters}."
            )
        big_npy = (
            MiniBatchKMeans(
                n_clusters=n_clusters,
                verbose=True,
                batch_size=256 * cpu_count(),
                compute_labels=False,
                init="random",
            )
            .fit(big_npy)
            .cluster_centers_.astype(np.float32)
        )
        n_vectors = int(big_npy.shape[0])

    # IVF needs at least ~39 training points per centroid (nlist <= N/39)
    # and nlist >= 1. Tiny datasets fall back to a Flat index instead of
    # crashing inside faiss.index_factory("IVF0,Flat").
    if n_vectors < 39:
        print(
            f"Small dataset ({n_vectors} vectors): using Flat index (no IVF training)."
        )
        index_added = faiss.IndexFlatL2(768)
        index_added.add(big_npy)
    else:
        n_ivf = max(1, min(int(16 * np.sqrt(n_vectors)), n_vectors // 39))

        # index_added
        index_added = faiss.index_factory(768, f"IVF{n_ivf},Flat")
        index_ivf_added = faiss.extract_index_ivf(index_added)
        index_ivf_added.nprobe = 1
        index_added.train(big_npy)

        batch_size_add = 8192
        for i in range(0, big_npy.shape[0], batch_size_add):
            index_added.add(big_npy[i : i + batch_size_add])

    final_path = Path(index_filepath_added)
    temporary = final_path.with_suffix(".index.part")
    try:
        faiss.write_index(index_added, str(temporary))
        reloaded = faiss.read_index(str(temporary))
        distances, ids = reloaded.search(np.ascontiguousarray(big_npy[:1]), 1)
        if (
            reloaded.d != 768 or not reloaded.is_trained or reloaded.ntotal != n_vectors
            or ids[0, 0] < 0 or not np.isfinite(distances[0, 0])
        ):
            raise RuntimeError("FAISS reloading or nearest-neighbor search failed.")
        temporary.replace(final_path)
    finally:
        temporary.unlink(missing_ok=True)
    print(f"Saved index file '{index_filepath_added}'")
    print(f"Index file for {model_name} generated successfully.")
