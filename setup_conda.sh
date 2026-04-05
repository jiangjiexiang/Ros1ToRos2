#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${1:-bagconv}"
PY_VER="${PY_VER:-3.10}"
MINICONDA_DIR="${MINICONDA_DIR:-$HOME/miniconda3}"

print_step() {
  echo "[setup] $*"
}

download_file() {
  local url="$1"
  local out="$2"

  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$out"
    return
  fi

  if command -v wget >/dev/null 2>&1; then
    wget -qO "$out" "$url"
    return
  fi

  echo "Error: neither curl nor wget found. Please install one of them first." >&2
  exit 1
}

install_miniconda_if_needed() {
  if command -v conda >/dev/null 2>&1; then
    return
  fi

  if [ -x "${MINICONDA_DIR}/bin/conda" ]; then
    export PATH="${MINICONDA_DIR}/bin:${PATH}"
    return
  fi

  print_step "conda not found, installing Miniconda to ${MINICONDA_DIR} ..."

  local arch
  arch="$(uname -m)"
  local installer_name
  case "$arch" in
    x86_64)
      installer_name="Miniconda3-latest-Linux-x86_64.sh"
      ;;
    aarch64|arm64)
      installer_name="Miniconda3-latest-Linux-aarch64.sh"
      ;;
    *)
      echo "Error: unsupported architecture: ${arch}" >&2
      exit 1
      ;;
  esac

  local installer_path
  installer_path="/tmp/${installer_name}"
  local installer_url
  installer_url="https://repo.anaconda.com/miniconda/${installer_name}"

  print_step "downloading ${installer_name} ..."
  download_file "$installer_url" "$installer_path"

  print_step "running Miniconda installer ..."
  bash "$installer_path" -b -p "$MINICONDA_DIR"

  export PATH="${MINICONDA_DIR}/bin:${PATH}"
  rm -f "$installer_path"
}

install_miniconda_if_needed

if ! command -v conda >/dev/null 2>&1; then
  echo "Error: conda still not available after installation." >&2
  exit 1
fi

ensure_conda_bash_init() {
  local bashrc="${HOME}/.bashrc"

  if [ -f "$bashrc" ] && grep -Fq ">>> conda initialize >>>" "$bashrc"; then
    return
  fi

  print_step "initializing conda for future bash shells ..."
  conda init bash >/dev/null
}

ensure_conda_bash_init

CONDA_BASE="$(conda info --base)"
# shellcheck disable=SC1091
source "${CONDA_BASE}/etc/profile.d/conda.sh"

accept_conda_tos_if_needed() {
  # Conda 24+ may require explicit ToS acceptance for default channels.
  if ! conda tos --help >/dev/null 2>&1; then
    return
  fi

  local channels=(
    "https://repo.anaconda.com/pkgs/main"
    "https://repo.anaconda.com/pkgs/r"
  )

  for ch in "${channels[@]}"; do
    conda tos accept --override-channels --channel "$ch" >/dev/null 2>&1 || true
  done
}

accept_conda_tos_if_needed

if conda env list | awk '{print $1}' | grep -Fxq "${ENV_NAME}"; then
  print_step "conda env '${ENV_NAME}' already exists, skipping creation."
else
  print_step "creating conda env '${ENV_NAME}' with python=${PY_VER} ..."
  if ! conda create -n "${ENV_NAME}" "python=${PY_VER}" -y; then
    echo "Error: conda env creation failed." >&2
    echo "If this is a ToS issue, run:" >&2
    echo "  conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main" >&2
    echo "  conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r" >&2
    exit 1
  fi
fi

print_step "activating env '${ENV_NAME}' ..."
conda activate "${ENV_NAME}"

print_step "installing/upgrading rosbags ..."
python -m pip install --upgrade pip
python -m pip install --upgrade rosbags

print_step "verifying installation ..."
if ! command -v rosbags-convert >/dev/null 2>&1; then
  echo "Error: rosbags-convert not found after install." >&2
  exit 1
fi

rosbags-convert --help >/dev/null

echo
echo "Done."
echo "Environment: ${ENV_NAME}"
echo "Python: $(python --version 2>&1)"
echo "Conda: $(command -v conda)"
echo "rosbags-convert: $(command -v rosbags-convert)"
echo
echo "Conda has been initialized for bash. To use 'conda' in this terminal now, run:"
echo "  source ~/.bashrc"
echo
echo "Next:"
echo "  conda activate ${ENV_NAME}"
echo "  ./ros1_to_ros2_bag.py /path/to/input.bag /path/to/output_bag_dir"
