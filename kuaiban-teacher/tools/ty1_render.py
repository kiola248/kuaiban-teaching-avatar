"""Transfer a reply job to the existing ty1 reconstruction container."""
import os
from pathlib import Path
import subprocess
import sys
from uuid import UUID

REMOTE = "/public/undergraduate/group3/ty1/reconstruction_20261115"
CONTAINER = "/mnt/ty1/reconstruction_20261115"


def main():
    job = Path(sys.argv[1]).resolve()
    run_id = str(UUID(job.name))
    remote_job = f"{REMOTE}/phase1_jobs/{run_id}"
    container_job = f"{CONTAINER}/phase1_jobs/{run_id}"
    container = os.getenv("TY1_CONTAINER", "lahm-gpu-priv-test")
    gpu = os.getenv("TY1_GPU", "2")
    if not container.replace("-", "").replace("_", "").isalnum() or not gpu.isdecimal():
        raise ValueError("Invalid ty1 container or GPU")
    tools = Path(__file__).resolve().parent
    frames_only = "--frames-only" in sys.argv[2:]
    driver_args = "--frames-only" if frames_only else ""
    command = (
        f"source /mnt/ty1/lhmpp-env.sh && export CUDA_VISIBLE_DEVICES={gpu} "
        f"OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 AVATAR_WORK_DIR={container_job} && "
        f"python -u {container_job}/drive_reply.py {driver_args} > {container_job}/job.log 2>&1 "
        f"|| {{ tail -60 {container_job}/job.log; exit 1; }}"
    )
    setup = [
        "option batch abort", "option confirm off",
        "open node4 -timeout=540 -rawsettings SendBuf=0",
        f"call mkdir -p {remote_job}/inputs",
        f'put "{job / "audio.wav"}" "{remote_job}/inputs/clone_voxcpm.wav"',
        f'put "{job / "answer.txt"}" "{remote_job}/inputs/answer.txt"',
        f'put "{tools / "drive_reply.py"}" "{remote_job}/drive_reply.py"',
        f'put "{tools / "render_reply_video.py"}" "{remote_job}/render_reply_video.py"',
        f'call docker exec {container} bash -lc "{command}"',
        "exit",
    ]
    downloads = [
        "option batch abort", "option confirm off",
        "open node4 -timeout=25 -rawsettings SendBuf=0",
        f'get "{remote_job}/reply.mp4" "{job / "rendered-full.mp4"}"',
        f'get "{remote_job}/close_driven/final.mp4" "{job / "rendered-close.mp4"}"',
        f'get "{remote_job}/full/preservation.json" "{job / "preservation.json"}"',
        f'get "{remote_job}/inputs/timing.json" "{job / "timing.json"}"',
        f'get "{remote_job}/inputs/face_motion.npz" "{job / "face_motion.npz"}"',
        "exit",
    ]
    if frames_only:
        downloads = downloads[:3] + downloads[-2:]
    if "--download-only" not in sys.argv[2:]:
        run_transfer(job / "transfer.txt", setup)
    for attempt in range(3):
        try:
            run_transfer(job / "download-only.txt", downloads)
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
    if frames_only:
        return
    for source, output in (("rendered-full.mp4", "reply.mp4"), ("rendered-close.mp4", "face-close.mp4")):
        browser_video(job / source, job / "audio.wav", job / output)


def run_transfer(script, commands, timeout=None):
    connection = os.getenv("TY1_WINSCP_SITE_FILE")
    if connection:
        site = Path(connection).read_text(encoding="utf-8-sig").splitlines()[0]
        if not site.startswith("open sftp://"):
            raise ValueError("Expected a WinSCP SFTP site")
        commands = [line.replace("open node4 ", site + " ", 1) if line.startswith("open node4 ") else line for line in commands]
    script.write_text("\n".join(commands) + "\n", encoding="utf-8-sig")
    default = Path(os.environ["LOCALAPPDATA"]) / "Programs/WinSCP/WinSCP.com"
    subprocess.run([os.getenv("WINSCP_COM", str(default)), f"/script={script}"], check=True, timeout=timeout)


def browser_video(source, wav, output):
    subprocess.run([
        os.getenv("FFMPEG", "ffmpeg"), "-nostdin", "-v", "error", "-y",
        "-i", str(source), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(output),
    ], check=True)


if __name__ == "__main__":
    main()
