# Field data collection protocol

No field data has been collected yet.

## Recording
- Get the field owner's permission. Avoid people, faces, vehicle numbers and house fronts.
- Use the robot camera (ESP32-CAM) at its mounted height and angle where possible; record which camera it was.
- Cover: morning, noon, evening; sun, shade, cloud; dry and wet soil; young and older plants; weed-heavy,
  crop-only and bare-soil patches; crop and weed touching or overlapping.
- Move slowly to limit blur. Keep clips short, one folder per session.
- Note per session: date, place (no exact address), crop, growth stage, weather, camera, recorder.

## Extracting frames (from `ai_engine`)
    ..\.venv\Scripts\python.exe -m tools.video_frame_extractor <clip.mp4> data\field_sessions\<session> --session <session> --every 1.0
Blurry and near-identical frames are skipped. `manifest.csv` records the source video, session, frame
number and time. Every frame starts as "not reviewed".

## Review and labelling
1. A person looks at every frame and rejects unusable ones.
2. Label in CVAT or Roboflow using `annotation_guide.md` (0 crop = sesame, 1 weed). If unsure, leave the
   frame out and list it for an agronomist.
3. Export in YOLO format with train/val/test. **All frames of one session go into one split only.**
4. Import as a new dataset in AI Studio. Keep some whole sessions only for testing.

Never train on the existing test images and never change labels without recording who and why.
