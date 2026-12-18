"""Synthetic only: one positive tail, one contrast, three spatial components."""

import itertools
import numpy as np
import nibabel as nb
from scipy.stats import norm, t
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from guards import check, write, run, table, probe
from fixture import phantom
from dense import components, LEFT, RIGHT, scalar
from film import metric


def order(ids, design_ids, x):
    check(
        len(set(ids)) == len(ids)
        and ids == design_ids
        and len(x) == len(ids)
        and np.isfinite(x).all()
        and np.linalg.matrix_rank(x) == x.shape[1],
        "invalid order or rank",
    )


def cluster(y, edges, weight, threshold):
    check(np.isfinite(y).all() and np.all(weight > 0), "invalid input")
    keep = y > threshold
    if not keep.any():
        return 0.0
    active = edges[keep[edges].all(1)]
    g = coo_matrix((np.ones(len(active)), active.T), shape=(len(y), len(y)))
    _, labels = connected_components(g, directed=False)
    return float(np.bincount(labels[keep], weights=y[keep] * weight[keep]).max())


def statistic(y):
    return y.mean(0) / (y.std(0, ddof=1) / np.sqrt(len(y)))


def smoke(d, palm=False):
    n = 8
    ids = [f"fixture-{i}" for i in range(n)]
    order(ids, ids, np.ones((n, 1)))
    table(d / "order.tsv", [dict(id=s, intercept=1) for s in ids])
    _, b, surfaces, _, _ = phantom(d)
    rng = np.random.default_rng(20261217)
    thresh = float(t.isf(norm.sf(3.1), df=n - 1))
    groups = list(components(b, surfaces))
    result = dict(
        fixture=True,
        flips=2**n,
        z=3.1,
        t=thresh,
        tail="positive only",
        correction="within component max mass * 3",
    )
    if palm:
        helptext = probe(["palm", "-help"], d, 60)["text"].lower()
        check(
            "z-score" in helptext
            and all(s in helptext for s in ["-cstat", "mass", "-ise", "-seed", "-s "]),
            "inspect PALM version and threshold units",
        )
    for j, label in enumerate(["left", "right", "volume"]):
        parts = groups[j : j + 1] if j < 2 else groups[2:]
        weights = np.concatenate([p[2] for p in parts])
        m = len(weights)
        offset = 0
        edges = []
        for _, _, w, spec in parts:
            edges.extend(e + offset for e, _ in spec.values())
            offset += len(w)
        edges = np.vstack(edges)
        if j == 2:
            check(
                not np.any((edges[:, 0] < len(parts[0][2])) != (edges[:, 1] < len(parts[0][2]))),
                "bridge",
            )
        y = rng.normal(size=(n, m))
        for kind in ["null", "positive"]:
            z = y.copy()
            if kind == "positive":
                z[:, :20] += 6
            mass = cluster(statistic(z), edges, weights, thresh)
            null = [
                cluster(statistic(z * np.array(sign)[:, None]), edges, weights, thresh)
                for sign in itertools.product((-1, 1), repeat=n)
            ]
            p = float(np.mean(np.array(null) >= mass))
            row = dict(mass=mass, within_component=p, across_three=min(1.0, 3 * p))
            check(kind == "null" or row["across_three"] < 0.05, "failed planted effect")
            dest = d / (label + "-" + kind)
            dest.mkdir()
            cmd = [
                "palm",
                "-o",
                "out",
                "-ise",
                "-n",
                "0",
                "-seed",
                "20261217",
                "-C",
                "3.1",
                "-Cstat",
                "mass",
            ]
            if j < 2:
                metric(dest / "values.func.gii", np.pad(z, ((0, 0), (0, 1))))
                metric(dest / "mask.func.gii", np.r_[np.ones(m), 0])
                from dense import mesh

                surface = surfaces[[LEFT, RIGHT][j]]
                metric(dest / "areas.func.gii", mesh(surface, m + 1)[2])
                cmd += [
                    "-i",
                    "values.func.gii",
                    "-m",
                    "mask.func.gii",
                    "-s",
                    str(surface),
                    "areas.func.gii",
                ]
            else:
                # Empty slab prevents between-label bridges even with 26-connectivity.
                img = np.zeros((13, 6, 6, n), "float32")
                img[:5] = z[:, :180].T.reshape((5, 6, 6, n))
                img[8:] = z[:, 180:].T.reshape((5, 6, 6, n))
                for f, a in [("values", img), ("mask", (img.std(-1) > 0).astype("float32"))]:
                    nb.save(nb.Nifti1Image(a, np.diag([2, 2, 2, 1])), dest / (f + ".nii.gz"))
                cmd += ["-i", "values.nii.gz", "-m", "mask.nii.gz"]
            write(dest / "palm-command.json", cmd)
            if palm:
                run(cmd, dest)
                matched = list(dest.glob("out*clusterm*fwep*"))
                check(len(matched) == 1, "verify PALM output convention")
                im = nb.load(matched[0])
                values = im.get_fdata()[img.std(-1) > 0] if j == 2 else np.ravel(im.agg_data())[:m]
                check(
                    np.isfinite(values).all() and np.all((values >= 0) & (values <= 1)), "PALM p values"
                )
                row["palm_min_p_times_3"] = min(1.0, 3 * float(values.min()))
                check(kind == "null" or row["palm_min_p_times_3"] < 0.05, "PALM planted effect failed")
            result[dest.name] = row
    result["palm"] = "passed" if palm else "not_run"
    write(d / "sign-flips.json", result)
