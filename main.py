"""ASTRAL AGE — entrypoint.

Copies the keyframes sheet (keyframes.jpg, made from video.mp4 with the
exact commands in RULES.txt) to the output directory as entry.png and
prints its path. Standard library only.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(HERE, "keyframes.jpg")
    if not os.path.isfile(src):
        raise FileNotFoundError(f"keyframes sheet missing: {src}")
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, out)
    if os.path.getsize(out) == 0:
        raise RuntimeError("copied entry.png is empty")
    print(out)


if __name__ == "__main__":
    main()
