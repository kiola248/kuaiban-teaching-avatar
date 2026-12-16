"""Render the existing classroom WAV once, without contacting TTS."""
import array, ast, json, math, os, shutil, struct, subprocess, sys, wave, zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
runtime = root / "runtime"
uid = "3aeb54c5-3b72-42b4-a997-42fd04e06eb2"
src = runtime / "speech" / (uid + ".wav")
job = runtime / "avatar-jobs" / uid
dest = runtime / "avatar-replies" / uid
ff = next(root.parent.glob("ffmpeg*/bin/ffmpeg.exe"), None) or Path(shutil.which("ffmpeg") or "ffmpeg")
probe = ff.with_name("ffprobe.exe")

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def audio(path):
    with wave.open(str(path)) as w:
        check(w.getparams()[:3] == (1,2,48000), "Expected mono PCM16 48kHz")
        n = w.getnframes()
        data = w.readframes(n)
        check(len(data)==2*n and any(data), "Truncated or silent input")
        return array.array("h", data)

def verify(folder):
    samples = audio(folder/"audio.wav")
    count = math.ceil(len(samples)/1920)
    timing = json.loads((folder/"timing.json").read_text())
    check(timing["frames"]==count and timing["fps"]==25 and timing["audio_samples"]==len(samples), "Timing mismatch")
    with zipfile.ZipFile(folder/"face_motion.npz") as z:
        with z.open("jaw_pose.npy") as f:
            check(f.read(8)==b"\x93NUMPY\x01\x00", "Unknown jaw file version")
            meta = ast.literal_eval(f.read(int.from_bytes(f.read(2),"little")).decode().strip())
            check(meta["shape"]==(count,3) and meta["descr"]=="<f4" and not meta["fortran_order"], "Unexpected jaw data")
            jaw = [v[0] for v in struct.iter_unpack("<fff",f.read())]
            check(len(jaw)==count and all(map(math.isfinite,jaw)) and max(jaw)>min(jaw), "Static or invalid jaw")
    report = dict(frames=count, jaw_range=[min(jaw),max(jaw)], seconds=len(samples)/48000)
    for name in ("reply.mp4","face-close.mp4"):
        path = folder/name
        streams = json.loads(subprocess.check_output([probe,"-v","error","-show_streams","-of","json",path]))["streams"]
        v = next(s for s in streams if s["codec_type"]=="video")
        check(int(v["nb_frames"])==count and abs(float(v["duration"])-count/25)<0.001, "Video timing mismatch")
        decoded = array.array("h", subprocess.check_output([ff,"-v","error","-i",path,"-vn","-ac","1","-ar","48000","-f","s16le","-"]))
        check(abs(len(decoded)-len(samples))<=1920,"Audio duration mismatch")
        score = sum(x*y for x,y in zip(samples,decoded))/math.sqrt(sum(x*x for x in samples)*sum(y*y for y in decoded))
        check(score>0.95, "Audio alignment mismatch")
        report[name] = round(score,5)
    print(report)
    return report

def main():
    if "--test" in sys.argv:
        verify(next((runtime/"avatar-replies").glob("b793*/reply.mp4")).parent)
        return
    samples = audio(src)
    print("Samples:",len(samples),"Frames:",math.ceil(len(samples)/1920),flush=True)
    if not dest.exists():
        job.mkdir(exist_ok=True,parents=True)
        if not (job/"audio.wav").exists():
            shutil.copyfile(src,job/"audio.wav")
        check(audio(job/"audio.wav")==samples,"Unexpected existing job")
        (job/"answer.txt").write_text("今天我们来学习王派快板的基本演奏技巧。",encoding="utf8")
        if "--prepare" in sys.argv:
            return
        os.environ["FFMPEG"]=str(ff)
        os.environ.setdefault("WINSCP_COM",str(Path.home()/"AppData/Local/Programs/WinSCP/WinSCP.com"))
        args = ["--download-only"] if "--download-only" in sys.argv else []
        subprocess.run([sys.executable,root/"tools/ty1_render.py",job,*args],cwd=root,check=True)
        report=verify(job)
        (job/"validation.json").write_text(json.dumps(report,indent=2))
        dest.parent.mkdir(exist_ok=True,parents=True)
        job.rename(dest)
    else:
        check(audio(dest/"audio.wav")==samples,"Existing reply differs")
        verify(dest)
    print(dest/"face-close.mp4")
    print("http://127.0.0.1:8787/media/avatar-replies/"+uid+"/reply.mp4")

if __name__=="__main__":
    main()
