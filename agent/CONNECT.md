# Connect the TensorGrid worker

1. Install Python 3.10 or newer, the NVIDIA driver and a supported NVIDIA GPU. Check that `nvidia-smi` shows your GPU.
2. Extract the ZIP into a new directory. Open a terminal in that directory.
3. Run `python -m pip install -r requirements.txt`.
4. In **Host → My Nodes → Edit**, set the **Training folder** (for example `D:\TensorGrid`) and the **Free disk for training**. The worker creates the folder if needed and runs jobs only inside it.
5. In **Host → My Nodes**, open the hardware check for the registered node. Copy its connection command. The local development command is `python agent.py --api http://localhost:5173/api --prompt-key`. Use your server's HTTPS address when connecting from another computer.
6. Copy the node key from the dashboard and paste it into the hidden terminal prompt. Keep this key private. Use a different key for each node.
7. Leave the process running. The dashboard checks the first NVIDIA GPU, VRAM, CPU model, physical cores, system RAM, accessible Python interpreters, the training folder, and that its drive has at least the free space you entered. Use **Edit specifications** if any advertised values are wrong.
8. Use Ctrl+C to stop the worker when no rental is running. Stopping during a rental interrupts the researcher's session.

For a one-time hardware check add `--once` to the command. To move the training folder, change it on the website. A running worker switches between jobs, without a restart. Simulated reports cannot verify hardware or unlock bookings. Verification checks agent reports and cannot prove the integrity of a host-controlled machine.

## GPU builds of PyTorch on Windows

`torch` from PyPI is CPU-only on Windows. To train on the GPU, researchers add PyTorch's own index to their dependency file, using a CUDA version that has builds for their Python version (see pytorch.org/get-started):

```
--index-url https://download.pytorch.org/whl/cu132
torch
```

Only PyPI and `https://download.pytorch.org/whl/...` are accepted as package sources.

## What the workspace guard does

A job can read and write its own folder, and read the Python installation, system fonts and CPU limits. Attempts to open other files, start programs or change the Windows registry are blocked and logged, and three attempts stop the job. Python worker processes (`num_workers`, `n_jobs`) run under the same guard. An ordinary error in a training script is reported as a failed job, never as a violation.

The guard runs inside the job's own Python process. Compiled code that a job brings along could bypass it, so use a separate Windows or Linux account for the worker if the machine holds sensitive files.

## Recovery and cleanup

Use the updated ZIP on both machines. If a host loses power, restart its worker with the same API address and node key. Leave it running so it can retry synchronization. Keep this directory private. Each worker uses a separate subdirectory and an exclusive lock.

The agent checks for stable checkpoint files every 15 seconds. If final synchronization fails or the agent restarts after a crash, it can retain one unsent checkpoint outside the job sandbox. The worker removes the training workspace and retries delivery of the recovery copy every 30 seconds while idle. It deletes that copy when the server confirms delivery or says it is no longer needed. If the host stays offline, the key is revoked or Drive access stays unavailable, cleanup of the pending copy cannot be guaranteed.
