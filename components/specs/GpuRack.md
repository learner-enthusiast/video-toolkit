# GpuRack

**Purpose:** a server rack of 8 GPU slots that light one by one, with a cost counter. First built for amazon-ergo B06 ("eight top NVIDIA GPUs … $370,000").

**Props:** `w`, `h` (box), `slotAt: number[]` (frame each slot lights), `cost?: {at, to, dur}` (rolling `$`, western grouping), `logo` (NVIDIA file under icons/logos), `label`.

**Look:** surface card, brand border/radius, 2×4 slots (mono "GPU"), lit slot = accent fill. Counter in accent mono under the slots.

**Motion:** slots pop with a spring; counter eases (easeOut) to `to`.
