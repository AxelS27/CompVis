import numpy as np


def split_into_cells(grid_img, rows, cols):

    import numpy as np

    img = np.array(grid_img)
    height, width, _ = img.shape

    cell_h = height / rows
    cell_w = width / cols

    cells = []

    for r in range(rows):
        row_cells = []

        for c in range(cols):

            y1 = int(round(r * cell_h))
            y2 = int(round((r + 1) * cell_h))

            x1 = int(round(c * cell_w))
            x2 = int(round((c + 1) * cell_w))

            cell = img[y1:y2, x1:x2]

            row_cells.append(cell)

        cells.append(row_cells)

    return cells