# Twelve thousand sudokus side by side

[![make.fun](https://make.fun/badge/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878.svg)](https://make.fun/bounty/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878)
[![rank](https://make.fun/badge/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878/ST221/sudokus-side-by-side/rank.svg)](https://make.fun/bounty/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878)
[![reward](https://make.fun/badge/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878/ST221/sudokus-side-by-side/reward.svg)](https://make.fun/bounty/u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-9x9-sudoku-blitz-fastest-exact-batch-4c839878)

Solves a file of 9x9 sudokus, one a line, 0 for a blank. Python 3.13, standard library only. `main.py` starts, `solver.py` solves.

`python3 main.py` reads each `.in` file in `/input` and writes the solved grids to `/output`. `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR` name other folders.

- A long whole number holds one bit for every puzzle and three boxes that share neither a band nor a stack. 27 numbers make a digit, and no step looks at a single puzzle.
- Digit after digit: out where another digit stands, out of the lines that the other two boxes of the band and of the stack need, placed where a box has one place left. Each digit uses at once what the one before has placed.
- An AND of long numbers takes three times as long as an OR or XOR in CPython, so digits are counted with full adders that hardly need any. Where a digit is placed takes one number for each nine places: 1 in the boxes that have it. Its cell in the box is the one not ruled out.
- About three puzzles in ten need a guess. They are written out as text, a cell with two digits left as one character that holds both. Such a line is read back as both guesses at once, and these are solved side by side again.
- The guess goes, where there is one, into a cell that shares a digit with another two-digit cell of its line: then the other one is settled too.
- In a sandbox a page of memory costs up to several microseconds when it is used for the first time. So every large table is dropped before the next one is made, freed memory is kept, and `main.py` compiles `solver.py` one function after the other. The grids are written into the memory the puzzles were read into, lines are joined a few hundred at a time, and all rounds after the first write into the same eight blocks. That leaves about 950 new pages a file; the first version took 2,000.
- After the first round the grids stay upright, one text for each bit of a byte, and a line is put together only when it is solved or goes on. About a third are refuted guesses that nobody needs to see.
- In the later rounds the number of operations counts more than their length: there all nine boxes stand in one number, nine numbers a digit.
- Once in the first round: three digits that must stand in one line of a box keep all others out of it.
- A guess counts as solved only if its grid was full before the last look at all lines, columns and boxes, and nothing broke in it.
- When the answers are written and the file is closed, `os._exit(0)` ends the program at once.
