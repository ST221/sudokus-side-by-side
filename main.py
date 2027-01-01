"""Starts solver.py, which solves every 9x9 sudoku of a file side by side.

The order matters for the time. Memory that a program touches for the first time costs up to several microseconds a page
in a sandbox, so it should be used again: first one block is asked for and dropped, and from then on malloc keeps what is
freed. Then solver.py is compiled one function after the other, so that the compiler needs the room for the largest of
them only, and not for all at once.
"""
import os

bytes(3 << 21)
space = {'__name__': '__main__'}
file = os.open(os.path.dirname(os.path.abspath(__file__)) + '/solver.py', os.O_RDONLY)
source = os.read(file, 1 << 20)
os.close(file)
# the parts of the file stand two empty lines apart
for part in source.split(b'\n\n\n'):
    exec(part, space)
