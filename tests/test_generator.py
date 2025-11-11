import os
import shutil
import subprocess


def test_generate_sample():
    outdir = "test_output"
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    cmd = ["python", "generate_posts.py", "--csv", "sample_questions.csv", "--outdir", outdir]
    res = subprocess.run(cmd, check=False)
    assert res.returncode == 0
    assert os.path.isdir(outdir)
    files = os.listdir(outdir)
    assert any(f.endswith('.jpg') for f in files)
