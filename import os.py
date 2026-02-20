import os
import glob
import csv
import math

import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

# ---- SÄTTED ----
FOLDER = "laevadH09"
OUT_CSV = "laevadH09_click_tulemused2.csv"

# telgede vahemikud (pane siia need, millega spectrogrammid tegid)
F_MIN, F_MAX = 0.0, 1.0      # Hz
T_MIN, T_MAX = 0.0, 3600.0   # s

g = 9.81                     # gravitatsioon


def process_one_image(path):
    """Näita üht pilti, lase sul 3× klikkida ja arvuta f_t_inf, f_P, f2, t1, t2, Δt, U, L."""
    img = Image.open(path).convert("L")
    arr = np.array(img)
    H, W = arr.shape

    # Näita pilti
    fig, ax = plt.subplots(figsize=(8, 4))
    # origin='upper' -> y = 0 on üleval; kasutame seda mappimisel
    ax.imshow(arr, cmap="gray", origin="upper", aspect="auto")
    ax.set_title(
        "1) Kliki PIIRSAGEDUSE horisontaalsele ribale\n"
        "(järel oota, kuni ilmuvad värvilised jooned)"
    )
    plt.tight_layout()

    # --- 1. klikk: piirsageduse rida (f_t_inf) ---
    print(f"\n{os.path.basename(path)}")
    print("Kliki piirsageduse horisontaalsele ribale (kauglained)...")
    pts = plt.ginput(1)  # [(x, y)]
    if not pts:
        plt.close(fig)
        raise RuntimeError("Ei saanud klikke (ginput katkestati).")
    x_ft, y_ft = pts[0]

    # kujutise koordinaat -> sagedus (F_MAX üleval, F_MIN all)
    f_t_inf = F_MAX - (y_ft / (H - 1.0)) * (F_MAX - F_MIN)
    print(f"  f_t_inf ≈ {f_t_inf:.6f} Hz")

    # arvuta f_P ja f2
    f_P = math.sqrt(3.0 / 2.0) * f_t_inf
    f2 = math.sqrt(2.0) * f_P
    print(f"  f_P = sqrt(3/2)*f_t_inf ≈ {f_P:.6f} Hz")
    print(f"  f2 = sqrt(2)*f_P       ≈ {f2:.6f} Hz")

    # joonista f_P ja f2 horisontaalsed jooned
    def freq_to_y(f):
        # vastupidine teisendus: sagedus -> y-piksel (F_MAX üleval)
        return (F_MAX - f) / (F_MAX - F_MIN) * (H - 1.0)

    y_fP = freq_to_y(f_P)
    y_f2 = freq_to_y(f2)

    ax.axhline(y_fP, color="yellow", linestyle="--", label="f_P")
    ax.axhline(y_f2, color="red", linestyle="--", label="f2")
    ax.legend(loc="lower right")
    ax.set_title(
        "2) Kliki, kus laevalaine haru ristub f_P joonega (t1)\n"
        "3) Kliki, kus haru ristub f2 joonega (t2)"
    )
    plt.draw()

    # --- 2. ja 3. klikk: t1 ja t2 ---
    print("Nüüd kliki järjest KAHEL korral laevalaine haru peal:")
    print("  1) ristumiskoht ALUMISE joonega (f_P) -> t1")
    print("  2) ristumiskoht ÜLEMIS joonega (f2)  -> t2")
    pts2 = plt.ginput(2)
    plt.close(fig)

    if len(pts2) < 2:
        raise RuntimeError("Ei saadud mõlemat (t1, t2) klikki.")

    (x1, y1), (x2, y2) = pts2

    # x -> aeg
    def x_to_time(x):
        return T_MIN + (x / (W - 1.0)) * (T_MAX - T_MIN)

    t1 = x_to_time(x1)
    t2 = x_to_time(x2)
    if t2 < t1:
        # kui kogemata klikkisid teist enne esimest, vahetame ringi
        t1, t2 = t2, t1

    delta_t = t2 - t1
    print(f"  t1 ≈ {t1:.3f} s")
    print(f"  t2 ≈ {t2:.3f} s")
    print(f"  Δt = t2 - t1 ≈ {delta_t:.3f} s")

    # laeva kiirus ja kaugus
    U = g / (2.0 * math.pi * f_t_inf)
    L = math.sqrt(6.0) * U * delta_t   # sinu valem: L = sqrt(6) * U * Δt

    print(f"  U ≈ {U:.6f} m/s")
    print(f"  L ≈ {L:.3f} m  ({L/1000.0:.3f} km)")

    return {
        "f_t_inf_Hz": f_t_inf,
        "f_P_Hz": f_P,
        "f2_Hz": f2,
        "t1_s": t1,
        "t2_s": t2,
        "delta_t_s": delta_t,
        "U_m_per_s": U,
        "L_m": L,
        "L_km": L / 1000.0,
    }


def main():
    image_paths = sorted(
        glob.glob(os.path.join(FOLDER, "*.png"))
        + glob.glob(os.path.join(FOLDER, "*.jpg"))
        + glob.glob(os.path.join(FOLDER, "*.jpeg"))
    )

    if not image_paths:
        print("Kaustas", FOLDER, "ei leitud ühtegi .png/.jpg faili")
        return

    rows = []
    for path in image_paths:
        fname = os.path.basename(path)
        try:
            res = process_one_image(path)
            res["filename"] = fname
            rows.append(res)
        except Exception as e:
            print(f"{fname}: VIGA ({e})")
            rows.append({
                "filename": fname,
                "f_t_inf_Hz": None,
                "f_P_Hz": None,
                "f2_Hz": None,
                "t1_s": None,
                "t2_s": None,
                "delta_t_s": None,
                "U_m_per_s": None,
                "L_m": None,
                "L_km": None,
            })

    # salvesta CSV
    fieldnames = [
        "filename",
        "f_t_inf_Hz",
        "f_P_Hz",
        "f2_Hz",
        "t1_s",
        "t2_s",
        "delta_t_s",
        "U_m_per_s",
        "L_m",
        "L_km",
    ]

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("\nKirjutasin tulemused faili:", OUT_CSV)


if __name__ == "__main__":
    main()