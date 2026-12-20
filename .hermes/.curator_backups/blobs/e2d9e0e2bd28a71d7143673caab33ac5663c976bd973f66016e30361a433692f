# Host GPU Driver Installation & NVIDIA Container Toolkit Setup (Ubuntu)

## 1. Safety Preflight & Driver Selection
1. **Identify the GPU**:
   ```bash
   lspci -nnk | grep -A4 -iE 'VGA|3D|NVIDIA'
   lsmod | grep -E 'nouveau|nvidia'
   ```
2. **Find Distro-Recommended Proprietary Drivers**:
   ```bash
   ubuntu-drivers list --gpgpu
   ```
   Prefer distro-supported open/proprietary packages (e.g., `nvidia-driver-595-open`). Never use third-party or arbitrary `.run` installer binaries.
3. **Hard Stop Before Reboot**:
   Do NOT reboot an active server/VM without explicit user authorization and verification that recovery access (e.g., Proxmox console, IPMI, hypervisor access) is available in case the network or display driver hangs.

## 2. Post-Reboot Verification
Confirm the proprietary NVIDIA driver took over from `nouveau`:
```bash
nvidia-smi
```
Verify the model (e.g., NVIDIA RTX A5000), total VRAM (e.g., ~24 GB), and driver/CUDA version.

## 3. NVIDIA Container Toolkit Configuration
1. **Add Repository**:
   ```bash
   curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
   curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | \
     sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' | \
     tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
   apt-get update && apt-get install -y nvidia-container-toolkit
   ```
2. **Configure Docker Daemon**:
   ```bash
   nvidia-ctk runtime configure --runtime=docker
   systemctl restart docker
   ```
3. **Test GPU Container Execution**:
   ```bash
   docker run --rm --gpus all nvidia/cuda:12.2.2-base-ubuntu22.04 nvidia-smi
   ```
   Ensure the GPU appears with the exact same VRAM and driver version as the host.
