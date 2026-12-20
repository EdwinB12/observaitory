/**
 * Moving between the coloured squares of a board with the keyboard (spec.md §8.4). The board is
 * one stop for Tab; the arrow keys, Home and End go from square to square.
 * Squares are given by their place on the board, counted from 0 and left to right.
 */

/** Where a key leads from the square at `from`: `from` itself at an edge, null for other keys. */
export function nextSquare(squares: number[], from: number, key: string, perRow: number): number | null {
  const i = squares.indexOf(from);
  if (key === "Home") return squares[0];
  if (key === "End") return squares[squares.length - 1];
  if (key === "ArrowRight") return squares[i + 1] ?? from;
  if (key === "ArrowLeft") return squares[i - 1] ?? from;
  if (key !== "ArrowDown" && key !== "ArrowUp") return null;
  // The next row that has a square, and in it the square nearest to this column.
  const row = (p: number) => Math.floor(p / perRow);
  const beyond = squares.filter((p) => (key === "ArrowDown" ? row(p) > row(from) : row(p) < row(from)));
  if (!beyond.length) return from;
  const target = row(key === "ArrowDown" ? beyond[0] : beyond[beyond.length - 1]);
  const away = (p: number) => Math.abs((p % perRow) - (from % perRow));
  return beyond.filter((p) => row(p) === target).reduce((best, p) => (away(p) < away(best) ? p : best));
}

/** Shown with a square's details when it is reached with the keyboard. */
export const KEYS_HINT = "<small>Arrow keys: other squares. Enter: list below.</small>";

/**
 * Keep one square of `board` in the Tab order, the last one visited. Squares carry their place in
 * `data-at`. Call the function returned each time the squares are drawn again.
 */
export function arrowKeys(board: HTMLElement, squares: number[], perRow: () => number): () => void {
  let current = squares[0];
  const square = (at: number) => board.querySelector<HTMLElement>(`[data-at="${at}"]`);
  const visit = (at: number) => {
    square(current)?.setAttribute("tabindex", "-1");
    current = at;
    square(at)?.setAttribute("tabindex", "0");
  };
  const placeOf = (e: Event) => (e.target as HTMLElement).closest<HTMLElement>("[data-at]")?.dataset.at;
  board.addEventListener("focusin", (e) => {
    const at = placeOf(e);
    if (at !== undefined) visit(Number(at));
  });
  board.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || placeOf(e) === undefined) return;
    const to = nextSquare(squares, current, e.key, perRow());
    if (to === null) return;
    e.preventDefault();
    square(to)?.focus();
  });
  return () => visit(current);
}
