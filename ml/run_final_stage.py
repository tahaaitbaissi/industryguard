"""Final stage: CNN-ext 3-seed finals, then the sequence-length ablation. Checkpointed."""
import json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
import torch

import ig_core as C

OUT, OUT2 = C.OUT, C.OUT2
SEEDS = [0, 1, 2]
FINAL_EPOCHS, PATIENCE = 100, 12
TUNE_EPOCHS = 40

(Xtr, ytr), (Xva, yva), (Xte, yte) = C.get_splits()


def append_row(path, row):
    pd.DataFrame([row]).to_csv(path, mode="a", header=not path.exists(), index=False)


def cnn_finals():
    params = json.loads((OUT2 / "best_CNN1D_ext.json").read_text())
    for s in SEEDS:
        ck = OUT2 / f"final_CNN1D_ext_seed{s}.json"
        if ck.exists():
            print(f"[CNN] seed {s} cached", flush=True)
            continue
        model, hist, info = C.train_nn("CNN1D", params, (Xtr, ytr, Xva, yva), seed=s,
                                       max_epochs=FINAL_EPOCHS, patience=PATIENCE)
        pva = C.predict_proba_nn(model, Xva)
        pte = C.predict_proba_nn(model, Xte)
        m = C.classification_metrics(yte, pte)
        predict = lambda X, mo=model: C.predict_proba_nn(mo, X)
        m.update(C.measure_inference(predict, Xte[:512]))
        m.update(train_time_s=info["train_time_s"], n_params=C.count_params(model), seed=s,
                 s_per_epoch=info["s_per_epoch"], n_epochs_run=info["n_epochs_run"],
                 best_epoch=info["best_epoch"])
        ck.write_text(json.dumps(m, indent=2))
        np.save(OUT2 / f"probs_test_CNN1D_ext_seed{s}.npy", pte)
        np.save(OUT2 / f"probs_val_CNN1D_ext_seed{s}.npy", pva)
        torch.save(model.state_dict(), OUT2 / f"model_CNN1D_ext_seed{s}.pt")
        print(f"[CNN] seed {s}: F1 {m['f1_macro']:.4f} AUC {m['roc_auc']:.4f} "
              f"({info['train_time_s']:.0f}s, {info['n_epochs_run']} ep)", flush=True)


def ablation():
    path = OUT2 / "ablation_seqlen.csv"
    for name in ("CNN1D", "TCN"):
        bp = OUT2 / f"best_{name}_ext.json"
        params = json.loads(bp.read_text()) if bp.exists() else C.BEST_V1[name]
        for cond, fn in (("full500", lambda X: X),
                         ("downsample250", lambda X: X[:, ::2]),
                         ("truncate250", lambda X: X[:, :250])):
            done = pd.read_csv(path) if path.exists() else pd.DataFrame()
            if len(done) and ((done.model == name) & (done.condition == cond)).any():
                print(f"[ablation] {name}/{cond} cached", flush=True)
                continue
            Xa, Xb = fn(Xtr), fn(Xva)
            model, hist, info = C.train_nn(name, params, (Xa, ytr, Xb, yva), seed=C.SEED,
                                           max_epochs=TUNE_EPOCHS, patience=PATIENCE)
            m = C.classification_metrics(yva, C.predict_proba_nn(model, Xb))
            row = dict(model=name, condition=cond, seq_len=Xa.shape[1],
                       receptive_field=(C.tcn_receptive_field(params["kernel_size"], params["n_levels"])
                                        if name == "TCN" else None),
                       **{f"val_{k}": v for k, v in m.items()},
                       train_time_s=info["train_time_s"], n_epochs_run=info["n_epochs_run"],
                       best_epoch=info["best_epoch"])
            append_row(path, row)
            print(f"[ablation] {name}/{cond}: val F1 {m['f1_macro']:.4f} "
                  f"({info['train_time_s']:.0f}s, {info['n_epochs_run']} ep)", flush=True)


if __name__ == "__main__":
    torch.set_num_threads(C.NTHREADS)
    t0 = time.perf_counter()
    cnn_finals()
    ablation()
    print(f"done in {(time.perf_counter()-t0)/60:.1f} min", flush=True)
