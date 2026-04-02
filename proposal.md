# Project Proposal: Automated Minesweeper Solver using Real-Time Computer Vision

## 1. Project Title and Problem Statement

**Project Title:** Multi-Stage Computer Vision Framework for Real-Time Minesweeper Automation and Solving.

**Problem Statement:**
Minesweeper is a classic logic-based puzzle game that requires precise identification of various cell states—including numbers, hidden tiles, flags, and mines—under tight constraints. Manually playing or even automating the game presents a significant computer vision challenge: the system must accurately interpret a dynamic graphical interface across different grid sizes (Beginner, Intermediate, Expert) and varying rendering styles. Small errors in classification (e.g., misidentifying a '2' as a '3') lead to immediate game failure. This project aims to bridge the gap between image perception and logical reasoning by developing a robust CV pipeline that can extract board states in real-time and provide a deterministic solution.

## 2. Dataset Source and Description

**Dataset Source:**
This project utilizes a custom-built dataset derived from real-time screen captures of the Minesweeper game environment (e.g., Google Minesweeper or Microsoft Minesweeper versions).

**Description:**
- **Templates:** A curated set of high-resolution template images representing each possible cell state (Tiles 1-8, Flag, Bomb, Closed Tile, and Opened Tile).
- **Runtime Data:** Dynamic screenshots captured via a screenshot API (PyAutoGUI/MSS) during active gameplay.
- **Format:** Images are processed as multi-channel (BGR) NumPy arrays for color analysis and converted to grayscale for robust template matching.

**Licensing and Permissions:**
The dataset consists of game assets used for educational and research purposes under the **Fair Use** doctrine. No proprietary game code is accessed; only the visual output is analyzed. The templates are generated specifically for this project's implementation.

## 3. Selected Methods

The project implements a hybrid Computer Vision approach to ensure both speed and accuracy:

1.  **Region of Interest (ROI) Selection:** A manual selection tool using `tkinter` to define the game boundaries precisely before the solver starts.
2.  **Spatial Grid Decomposition:** A custom algorithm that calculates cell dimensions based on the defined ROI and split the board into an $N \times M$ matrix of sub-images.
3.  **Template Matching (OpenCV):** For complex icons like flags and bombs, we use **Normalized Cross-Correlation (`cv2.TM_CCOEFF_NORMED`)**. This method is effective because flags and bombs are distinct icons that remain consistent in shape.
4.  **Feature Extraction via Color Centroids:** For numerical cells (1-5) and empty states, we utilize **Average BGR Color Analysis**. We calculate the mean color of the cell and use the **Euclidean Distance (L2 Norm)** between the current cell and our reference template colors to classify the cell state.
5.  **Deterministic Logic Engine:** Once the board state is digitized into a numerical matrix, a logic solver applies Minesweeper rules (neighbor counting and elimination) to determine safe moves or flags.

## 4. Evaluation Metrics and Success Criteria

**Evaluation Metrics:**
- **Classification Accuracy:** The percentage of cells correctly identified during the "scan" phase.
- **Mean Inference Time:** The average time taken to capture, split, classify, and decide on a move (target: < 300ms per cycle).
- **Game Win Rate:** The percentage of games won on "Intermediate" and "Expert" difficulty levels.

**Success Criteria:**
- Achieve >98% classification accuracy on a standard Minesweeper board.
- Successfully solve a "Beginner" board in under 10 seconds.
- Maintain a consistent 0% false-positive rate for mine identification (since one error ends the game).

## 5. References

1.  **Bradski, G., & Kaehler, A. (2008).** *Learning OpenCV: Computer Vision with the OpenCV Library*. O'Reilly Media. (Standard text for template matching and image processing techniques).
2.  **Maini, R., & Aggarwal, H. (2009).** *Study and Comparison of Various Image Edge Detection Techniques*. International Journal of Image Processing (IJIP). (Used for understanding the foundational image segmentation and grid detection).
3.  **Kaye, R. (2000).** *Minesweeper is NP-complete*. The Mathematical Intelligencer, 22(2), 9-15. (Provides the mathematical foundation for why automated solving is a non-trivial computational problem).
