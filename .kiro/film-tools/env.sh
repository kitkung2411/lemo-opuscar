# Source in every command of a film session:  . .kiro/film-tools/env.sh
# (the sandbox clears /tmp and keeps ~/.local read-only, so everything lives under /projects/sandbox/.tools)
export PATH=/projects/sandbox/.tools:$PATH
export UV_PYTHON_INSTALL_DIR=/projects/sandbox/.tools/uv-python
export UV_CACHE_DIR=/projects/sandbox/.tools/uv-cache
export HF_HOME=/projects/sandbox/.tools/hf-cache
