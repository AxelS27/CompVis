def get_neighbors(matrix, r, c):

    rows = len(matrix)
    cols = len(matrix[0])

    neighbors = []

    for dr in [-1, 0, 1]:
        for dc in [-1, 0, 1]:

            if dr == 0 and dc == 0:
                continue

            nr = r + dr
            nc = c + dc

            if 0 <= nr < rows and 0 <= nc < cols:
                neighbors.append((nr, nc))

    return neighbors


def solve_step(matrix):

    rows = len(matrix)
    cols = len(matrix[0])

    safe_moves = []
    mine_moves = []

    for r in range(rows):
        for c in range(cols):

            val = matrix[r][c]

            if val > 0:

                neighbors = get_neighbors(matrix, r, c)

                closed = []
                known_mines = 0

                for nr, nc in neighbors:

                    if matrix[nr][nc] == -1:
                        closed.append((nr, nc))

                    if matrix[nr][nc] == 9:
                        known_mines += 1

                if len(closed) > 0:

                    if len(closed) == val - known_mines:

                        for cell in closed:
                            if cell not in mine_moves:
                                mine_moves.append(cell)

                    if known_mines == val:

                        for cell in closed:
                            if cell not in safe_moves:
                                safe_moves.append(cell)

    return safe_moves, mine_moves