# Sourced by render scripts: put Remotion's WebGL (MapWorld, Scene3D) on the NVIDIA card (pipeline/gpu.md).
# On a PRIME laptop, --gl=angle can fail to create a context, and ANGLE over EGL picks the integrated GPU unless
# EGL is pinned to NVIDIA's driver. Sets REMOTION_GL; an exported REMOTION_GL wins.
NVIDIA_EGL=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
if [ -f "$NVIDIA_EGL" ]; then
  export __EGL_VENDOR_LIBRARY_FILENAMES="$NVIDIA_EGL"
  REMOTION_GL="${REMOTION_GL:-angle-egl}"
else
  REMOTION_GL="${REMOTION_GL:-angle}"
fi
# MapWorld cancels the render if its WebGL renderer doesn't contain this (a deliberate CPU side job: REMOTION_GL=swangle).
if [ "$REMOTION_GL" != swangle ] && command -v nvidia-smi > /dev/null; then
  export REMOTION_REQUIRE_GL="${REMOTION_REQUIRE_GL-NVIDIA}"
else
  unset REMOTION_REQUIRE_GL
fi
