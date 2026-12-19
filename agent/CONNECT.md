# Connect the TensorGrid worker

1. Install Python 3.10 or newer, the NVIDIA driver and a supported NVIDIA GPU. Check that `nvidia-smi` shows your GPU.
2. Extract the ZIP into a new directory. Open a terminal in that directory.
3. Run `python -m pip install -r requirements.txt`.
4. In **Host → My Nodes**, open the hardware check for the registered node. Copy its connection command. The local development command is `python agent.py --api http://localhost:5173/api --prompt-key`. Use your server's HTTPS address when connecting from another computer.
5. Copy the node key from the dashboard and paste it into the hidden terminal prompt. Keep this key private. Use a different key for each node.
6. Leave the process running. The dashboard checks the first NVIDIA GPU, VRAM, CPU model, physical cores, system RAM, total capacity of the worker volume and accessible Python interpreters. Use **Edit specifications** if any advertised values are wrong.
7. Use Ctrl+C to stop the worker when no rental is running. Stopping during a rental interrupts the researcher's session.

For a one-time hardware check add `--once` to the command. Use `--work-dir` to choose the location for job files before verifying the node. The default is the system temporary volume. Simulated reports cannot verify hardware or unlock bookings. Verification checks agent reports and cannot prove the integrity of a host-controlled machine.

## Recovery and cleanup

Use the updated ZIP on both machines. If a host loses power, restart its worker with the same API address, node key and work directory. Leave it running so it can retry synchronization. Keep this directory private. Each worker uses a separate subdirectory and an exclusive lock.

The agent checks for stable checkpoint files every 15 seconds. If final synchronization fails or the agent restarts after a crash, it can retain one unsent checkpoint outside the job sandbox. The worker removes the training workspace and retries delivery of the recovery copy every 30 seconds while idle. It deletes that copy when the server confirms delivery or says it is no longer needed. If the host stays offline, the key is revoked or Drive access stays unavailable, cleanup of the pending copy cannot be guaranteed.
