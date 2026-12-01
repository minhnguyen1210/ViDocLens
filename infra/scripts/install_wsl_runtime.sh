#!/usr/bin/env bash
# One-time WSL2 Ubuntu 24.04 setup for ADR-P6-001/003: Docker Engine, NVIDIA Container Toolkit,
# Tailscale. Run by the owner with sudo, or from Windows as root without a password:
#   wsl -d Ubuntu-24.04 -u root -- env VIDOCLENS_USER=vidoclens bash infra/scripts/install_wsl_runtime.sh
# Nothing here stores, reads or prints a secret. Does not install a Linux NVIDIA driver (WSL uses the
# Windows driver) and does not change CUDA. Sources: official apt repositories of each vendor.
set -euo pipefail

if ! grep -qi microsoft /proc/version || [ "$(. /etc/os-release && echo "$VERSION_CODENAME")" != "noble" ]; then
  echo "Expected WSL2 Ubuntu 24.04 (noble); stopping." >&2
  exit 1
fi
if [ "$(ps -p 1 -o comm=)" != "systemd" ]; then
  echo "systemd is not PID 1; enable [boot] systemd=true in /etc/wsl.conf and restart WSL." >&2
  exit 1
fi

TARGET_USER="${VIDOCLENS_USER:-${SUDO_USER:-$USER}}"
if [ "$(id -u)" = 0 ]; then sudo() { "$@"; }; fi

sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg

# Docker Engine (docs.docker.com/engine/install/ubuntu)
if ! command -v docker >/dev/null; then
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu noble stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
sudo usermod -aG docker "$TARGET_USER"

# NVIDIA Container Toolkit (docs.nvidia.com/datacenter/cloud-native/container-toolkit)
if ! command -v nvidia-ctk >/dev/null; then
  curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
    | sudo gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
  curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
    | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
    | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y nvidia-container-toolkit
fi
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl enable --now docker
sudo systemctl restart docker

# Tailscale (pkgs.tailscale.com). Login is done by the owner in the browser afterwards.
if ! command -v tailscale >/dev/null; then
  curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg \
    | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null
  curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.tailscale-keyring.list \
    | sudo tee /etc/apt/sources.list.d/tailscale.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y tailscale
fi
sudo systemctl enable --now tailscaled

echo
echo "== versions"
docker --version
nvidia-ctk --version | head -1
tailscale version | head -1
echo
echo "== GPU inside a container (pulls nvidia/cuda base image ~100 MB once)"
sudo docker run --rm --gpus all nvidia/cuda:12.6.3-base-ubuntu24.04 nvidia-smi --query-gpu=name,memory.total --format=csv
echo
echo "Done. Next (owner): run 'sudo tailscale up' and log in with your own account in the browser."
echo "Open a new WSL shell so the docker group applies without sudo."
