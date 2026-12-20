# 60 fps scoping (2026-12-07, read-only look - no code changed; USER: Keaton may be working on it, a separate
# "Battle for Bersia 60fps" branch is the other option)

## How a frame runs now (CGame::UpdateMissionStageLoop 0x69BC40, same shape in the other stage loops)
1. Game step (GameMain::UpdateStage 0x69C6C0): logic objects (model pool 0xA62358: slot 1 / 2 Update / 3 PostUpdate),
   troops -> their views (K2Troop::UpdateState -> view slot 3 -> UnitAnim_Update: animation time, root motion),
   projectiles' Update, effects (EffectInstance::Update +1 tick, via CStrKernel::RebuildActiveIdVector), interfaces,
   camera (CGame::UpdatePausedCameraAndUI), managed objects (UpdateManagedObjects, dt = 1/30 s). Frame counter 0xA62390.
2. Draw (CGame::RenderStageFrame 0x69C570) - skipped when the PC is behind (IntervalTimer_CheckElapsed 0x75C830):
   views slot 4 (UnitAnim_UpdateWorldTransform: model matrix from the view's basis), projectiles' Render (matrix only),
   managed objects slot 0x10 / 0x14, PrepareAndRenderScene (culling, CStrAniObject::Update = skeleton at the time the
   game step sent with message 0x44D), geometry / transparent / particle passes, 2D layers, HDR.
3. Wait (FrameTimer::WaitInterval 0x75C7F0, interval 1000 / 30 from CFrameTimer 0x75C670; test 40 replaces it, fw_wait).
Everything in the game moves a fixed amount per step; the online turn is one step.

## What 60 fps needs (keep 30 game steps, draw an extra in-between frame)
- Where: fw_wait already knows the frame timing - at the half-way point it could call one extra draw.
- Draw-only, so online sync is untouched: nothing from step 1 may run in the extra draw (step 2 is draw-only - checked
  for test 39: projectiles' Render, view slot 4, interfaces' OnReset are no-ops or matrices).
- Interpolate in the extra draw (previous step -> current step, halfway), restore afterwards:
  - unit models: UnitAnim basis + position (12 floats per unit, side table keyed by UnitAnim) in
    UnitAnim_UpdateWorldTransform 0x827E10;
  - animation: the render object's time (+0x84, and blend +0x94 / +0x98) half a step back;
  - projectiles: K2Projectile::Render 0x692190 basis;
  - camera: CD3DCamera::SetViewParams 0x885C70 eye / look-at;
  - particles / effects: tick per game step (stay 30 Hz, look slightly steppy) unless interpolated later.
- To check one by one: ~10 effect classes read the frame counter or the clock themselves (Mist, Rain_Bounce,
  PropFire, PropSmoke, Cannon, BloodBomb, IceMagic_Piece, Trail_Arrow, GlobalFXScript, river view) - those that use the
  real clock are fine, the frame-counter ones would not move in the extra draw (fine) - anything advanced per DRAW call
  would run double speed (to find).
- Frame skipping when behind stays as it is (the extra draw is simply skipped then).

## Size / risk
Moderate-large: ~6 hooks, a per-unit side table, camera and projectile history, then visual tuning that needs videos
from a real PC (cannot be seen here). Online safety is good by design (draw-only). Main risks: jitter if a history is
missed (units snapping back half a step), effects at the wrong speed, cost of drawing twice on weak PCs.

## Other renderers (USER 2026-12-07)
Keaton tried Vulkan (DXVK-style) - did not work well; then Direct3D 12 (D3D9On12) - effects did not display correctly and
there were desyncs (TEST41's per-turn FPU reset came from that). So: stay on the game's own Direct3D 9; no multi-threading
of the battle (lockstep needs the same order of work on every PC); 60 fps only as interpolated extra draws.
