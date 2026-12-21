# Model register

| Asset | Use | Source |
| --- | --- | --- |
| OpenCV Haar frontal cascade | Precheck only | Installed OpenCV data directory |
| face.task | MediaPipe 478 face landmarks | [Google float16 v1](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task) |
| pose.task | MediaPipe Lite 33 pose landmarks | [Google float16 v1](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task) |
| model.onnx | Optional raw CPU inference | Operator supplied, no task interpretation |

The installer pins SHA-256 values. The runtime reports the loaded digest at /api/v1/models. Restart after replacing assets. Test copies are ignored by Git. [Face bundle metadata](https://huggingface.co/ipsilondev/mediapipe-face-landmarker) and [pose bundle metadata](https://huggingface.co/ipsilondev/mediapipe-pose-landmarker) identify Apache 2.0 and provide checksums. Confirm upstream distribution terms and attribution before redistribution. No third-party clinical weights or training data are included. [Fitzpatrick17k](https://github.com/mattgroh/fitzpatrick17k) has noncommercial restrictions and separate image rights, so it was excluded.

Use a separate environment for optional ONNX Runtime. Pass named arrays to infer_onnx. Validate preprocessing, tensor shapes, licensing, version, evaluation cohorts and output interpretation for each new model before exposing it. No PyTorch diagnostic adapter is enabled.
