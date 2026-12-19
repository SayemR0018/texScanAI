import numpy as np


def intervals(class_rankings, repeats=1000, seed=0):
    """Percentile bootstrap using one common image draw across all classes."""
    if repeats < 1000:
        raise ValueError("At least 1000 image resamples required")
    rng = np.random.default_rng(seed)
    n = len(class_rankings[0].truth)
    draws = np.full((repeats, len(class_rankings), 2), np.nan)
    for i in range(repeats):
        weights = np.bincount(rng.integers(n, size=n), minlength=n)
        for j, ranking in enumerate(class_rankings):
            result = ranking.ap(weights)
            if result is not None:
                values, _ = result
                draws[i, j] = [values[0], values.mean()]

    def bounds(samples):
        valid = samples[np.isfinite(samples[:, 0])]
        if not len(valid):
            return None
        return {
            "n": len(valid),
            "ap50": np.percentile(valid[:, 0], [2.5, 97.5]).tolist(),
            "ap50_95": np.percentile(valid[:, 1], [2.5, 97.5]).tolist(),
        }

    return {
        "seed": seed,
        "resamples": repeats,
        "level": 0.95,
        "macro": bounds(draws.mean(axis=1)),
        "per_class": [bounds(samples) for samples in draws.transpose(1, 0, 2)],
    }
