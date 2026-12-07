"""T-017: model-independent camera solve for the 0-10 s model video using Blender's libmv tracker.

  Blender -b --factory-startup --python blender/qa_camsolve.py -- <out_dir> [<clip.mp4>]

Steps: load the clip (1080x1920 proxy of the 2160x3840 video, frames 1..300), detect
features, track forward/backward, clean, solve the camera with focal + k1 refined, and
write <out_dir>/track_solve.json (solve error, focal, per-frame camera matrices in the
reconstruction frame, reconstructed bundle points). Placement into the model frame
(7-dof) is a separate step (qa_camplace.py) so nothing here depends on the model.
"""
import bpy, sys, os, json, functools, builtins
print = functools.partial(builtins.print, flush=True)
print('START')
ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = os.path.abspath(ARGS[0]); os.makedirs(OUT, exist_ok=True)
CLIP = ARGS[1] if len(ARGS) > 1 else '/private/tmp/claude-501/s/711509588568/scratchpad/trk/clip.mp4'

clip = bpy.data.movieclips.load(CLIP)
N = clip.frame_duration; print('LOADED', N, clip.size[:])
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, N; sc.active_clip = clip
tr = clip.tracking; st = tr.settings
st.default_pattern_size, st.default_search_size = 15, 61
st.default_motion_model = 'Affine'; st.default_correlation_min = 0.75
st.default_frames_limit = 0; st.use_default_brute = False
cam = tr.camera; cam.sensor_width = 36.0; cam.units = 'MILLIMETERS'; cam.focal_length = 80.0
st.refine_intrinsics_focal_length = True
try: st.refine_intrinsics_radial_distortion = True
except Exception: pass

# headless: borrow any area and turn it into a clip editor
win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
scr = win.screen if win else bpy.data.screens[0]
area = scr.areas[0]; area.type = 'CLIP_EDITOR'
space = area.spaces.active; space.clip = clip; space.mode = 'TRACKING'
region = [r for r in area.regions if r.type == 'WINDOW'][0]

def ov(**k):
    return bpy.context.temp_override(window=win, screen=scr, area=area, region=region, space_data=space, edit_movieclip=clip, **k)

KEYS = [1, 150, 290]
for kf in KEYS:
    sc.frame_set(kf); space.clip_user.frame_current = kf
    with ov():
        bpy.ops.clip.detect_features(placement='FRAME', margin=24, threshold=0.002, min_distance=20)
    print('DETECT', kf, len(tr.tracks))
    with ov():
        bpy.ops.clip.select_all(action='SELECT')
    for back in (False, True):
        sc.frame_set(kf); space.clip_user.frame_current = kf
        with ov():
            bpy.ops.clip.track_markers(backwards=back, sequence=True)
    # freeze: deselect so the next keyframe's tracking only runs new features
    for t in tr.tracks: t.select = False
print('TRACKS', len(tr.tracks))
with ov():
    bpy.ops.clip.select_all(action='SELECT')
    bpy.ops.clip.clean_tracks(frames=15, error=0, action='DELETE_TRACK')
print('AFTER_CLEAN', len(tr.tracks))

def solve():
    with ov():
        bpy.ops.clip.solve_camera()
    return tr.reconstruction.average_error
tr.objects[0].keyframe_a, tr.objects[0].keyframe_b = 1, 120
st.use_keyframe_selection = True
err = solve(); print('SOLVE1', err, cam.focal_length, tr.reconstruction.is_valid)
# drop bad tracks and re-solve
for it in range(3):
    bad = [t for t in tr.tracks if t.has_bundle and t.average_error > max(0.5, 2 * err)] + [t for t in tr.tracks if not t.has_bundle]
    for t in tr.tracks: t.select = t in bad
    if not bad: break
    with ov():
        bpy.ops.clip.delete_track()
    err = solve(); print('SOLVE', it + 2, err, cam.focal_length, len(tr.tracks))

rec = tr.reconstruction
out = dict(solve_error_px_proxy=err, solve_error_px_fullres=err * 4, focal_mm_36=cam.focal_length,
           k1=getattr(cam, 'k1', None), n_tracks=len(tr.tracks), clip=CLIP, proxy_scale=0.25, fps=30,
           cameras={c.frame: [list(r) for r in c.matrix] for c in rec.cameras},
           bundles={t.name: dict(xyz=list(t.bundle), err=t.average_error,
                                 obs={m.frame: list(m.co) for m in t.markers if not m.mute}) for t in tr.tracks if t.has_bundle})
json.dump(out, open(os.path.join(OUT, 'track_solve.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'track_solve.blend'))
print('DONE', err, cam.focal_length, len(out['cameras']), len(out['bundles']))
