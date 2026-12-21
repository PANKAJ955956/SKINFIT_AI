# Vision pipeline

Pillow checks declared MIME against the decoded format. JPEG, PNG and WebP stills are limited to 15 MiB by default and 12 megapixels. Image processing applies orientation and limits the longest side to 1200 pixels. OpenCV measures illumination and Laplacian variance. A single Haar detection with adequate resolution, contrast and focus is required before face landmarks. Failing either detector stops analysis.

The eye line determines rotation. Convex hulls around five MediaPipe landmark groups approximate forehead, nose, cheeks and chin. Median OpenCV Lab channel values are image statistics. Contours above the regional a-channel baseline by 12 units or below the L-channel baseline by 28 are candidate red or dark contrast patches. The thresholds and size filters are heuristics. Findings have no probability or clinical severity. Illumination, camera processing, facial hair and cosmetics can change the result.

Pose requires visible shoulders, hips and ankles. Shoulder slope and shoulder-midpoint to hip-midpoint inclination are computed in pixels. Keep the camera level and repeat at the same distance. Only angle history is recorded when profile height and weight exist. Spine shape and forward-head position cannot be inferred by this frontal workflow.

Use `python scripts/evaluate.py labels.csv` with tone,lighting,truth,prediction columns and binary labels from an authorized evaluation set. Each row is one decision. Empty denominators produce null. The tool reports false positives, precision, recall and F1 per group. No clinical performance estimate has been established.
