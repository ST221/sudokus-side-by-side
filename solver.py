"""Solve every 9x9 sudoku of a file, all of them side by side.

A long whole number holds one bit for each puzzle and each of three boxes that share neither a band nor a stack: 1 if
a digit is ruled out at one place of the box. 27 such numbers make a digit. No step looks at a single puzzle, and as
an AND of long numbers takes three times as long as an OR or XOR, most steps do without.

Puzzles that stay open are written out with what is known, and both digits of a cell that has two left in one
character. A line read back is both guesses at once, and all guesses are solved side by side again.

main.py compiles this file part by part: two empty lines stand between the parts, and nowhere else.
"""
import os
from itertools import compress

number = int.from_bytes
FULL_GRID = b'123456789456789123789123456231564897564897231897231564312645978645978312978312645\n'
# Box i of group g stands in band i and stack i + g. The cells in the order of the numbers: group, place, box.
ORDER = [27 * i + p // 3 * 9 + (i + g) % 3 * 3 + p % 3 for g in range(3) for p in range(9) for i in range(3)]
# The same for fewer lines: nine numbers a digit, each with all nine boxes. A third of the operations, on longer numbers.
NINE = [27 * (b // 3) + p // 3 * 9 + b % 3 * 3 + p % 3 for p in range(9) for b in range(9)]
FEW = 6000                    # up to so many lines are worked that way
FIRST = 9                     # turns for all puzzles
TRIOS = 4                     # with so many of them left full_lines() looks, once: it costs a third of a turn
LATER = 5                     # turns for guesses
LAST = 3                      # turns with nine boxes in a number, and one more for
MANY = 1500                   # more than so many lines


def turn(a, b, c, d, m, n):
    """Four numbers as the rows of a 4 by 4 square of bits in every half byte: rows become columns. m is 0x33 in every
    byte, n 0x55."""
    t = (a >> 2 ^ c) & m; c ^= t; a ^= t << 2
    t = (b >> 2 ^ d) & m; d ^= t; b ^= t << 2
    t = (a >> 1 ^ b) & n; b ^= t; a ^= t << 1
    t = (c >> 1 ^ d) & n; d ^= t; c ^= t << 1
    return a, b, c, d


def read(text, size, both, order, wide):
    """8 * size puzzles as 9 lists of 27 numbers, where each digit does not stand, and one list for the cells where none
    stands. both: 4 * size lines that hold two guesses each. wide: the boxes in a number, 3 (order is ORDER) or 9
    (NINE, only with both)."""
    ones = number(b'\1' * (wide * size), 'little')
    full = ones * 255
    m = ones * 0x33
    n = ones * 0x55
    # a character is 0x30 + digit: two of them in one byte, and the threes taken off
    off = ones * 0x30 ^ (ones * 0x30) << 4
    away = []
    free = []
    for p in range(0, 81, wide):
        i, j, k, *_ = places = order[p:p + wide]
        if wide > 3:
            a, b, c, d = turn(*[number(b''.join([text[q + i::328] for i in places]), 'little')
                                for q in (0, 82, 164, 246)], m, n)
        elif both:
            # a byte is one digit for each guess, as solve() made it
            a, b, c, d = turn(*[number(b''.join((text[q + i::328], text[q + j::328], text[q + k::328])), 'little')
                                for q in (0, 82, 164, 246)], m, n)
        else:
            a, b, c, d, e, f, g, h = [number(b''.join((text[q + i::656], text[q + j::656], text[q + k::656])), 'little')
                                      for q in range(0, 656, 82)]
            a, b, c, d = turn(a ^ e << 4 ^ off, b ^ f << 4 ^ off, c ^ g << 4 ^ off, d ^ h << 4 ^ off, m, n)
        blank = (a | b | c | d) ^ full
        free.append(blank)
        A = a ^ full; B = b ^ full; D = d ^ full
        d |= blank
        e = c | d; f = c ^ full | d
        w = A | b; x = a | B; y = A | B
        # where each digit does not stand, nor a blank
        away.append((w | e, x | e, y | e, a | b | f, w | f, x | f, y | f, a | D, A | D))
    return [[*x] for x in zip(*away)], free


def several(a, b, c, d, e, f, g, h, i, full):
    """Where two or more of nine are not ruled out. Full adders: of three numbers the majority and the odd bit."""
    n = b ^ full; x = a ^ n; y = b ^ (x | n ^ c); a = x ^ c
    n = e ^ full; x = d ^ n; y |= e ^ (x | n ^ f); d = x ^ f
    n = h ^ full; x = g ^ n; y |= h ^ (x | n ^ i); g = x ^ i
    n = d ^ full
    return y | n ^ (a ^ n | n ^ g)


def begin(o, free, full):
    """Of a digit, o: where it does not stand. That becomes what is ruled out: in a cell with a given the other digits,
    in a box with this digit given all its other cells. Returned: 1 in the boxes where it is given."""
    placed = []
    for p in range(0, len(o), 9):
        a, b, c, d, e, f, g, h, i = o[p:p + 9]
        t = a ^ b ^ c ^ d ^ e ^ f ^ g ^ h ^ i          # nine ones, or eight where it is given
        placed.append(t ^ full)
        o[p:p + 9] = [x ^ y | x ^ t for x, y in zip(o[p:p + 9], free[p:p + 9])]
    return placed


def cells(state, more):
    """A digit alone in its cell: ruled out in the other cells of the box. more: where a cell has several left."""
    for e in state:
        for p in range(0, len(e), 9):
            a, b, c, d, f, g, h, i, j = e[p:p + 9]
            A, B, C, D, F, G, H, I, J = more[p:p + 9]
            # 1 where it is not alone. That is so in all nine cells or in eight, so the odd bit of the nine is 1 where
            # it is alone nowhere. (Alone in two cells of a box: a wrong guess, and it stays wrong.)
            A |= a; B |= b; C |= c; D |= d; F |= f; G |= g; H |= h; I |= i; J |= j
            t = A ^ B ^ C ^ D ^ F ^ G ^ H ^ I ^ J
            e[p:p + 9] = (a | t ^ A, b | t ^ B, c | t ^ C, d | t ^ D, f | t ^ F, g | t ^ G, h | t ^ H, i | t ^ I,
                          j | t ^ J)


def sweep(state, placed, taken, size, full):
    """Digit after digit, so that each one uses what the ones before have just placed. placed: a number for each nine
    places, 1 in the boxes where the digit stands; taken: where any digit stands. The digit itself stands where it is
    placed and not ruled out, so no table is kept of that.
    1. It is out where another digit stands.
    2. Three boxes of a band: it stands once in each line and once in each box. Where no choice of the two other places
       is left, it is out in three cells at once.
    3. The same for the three boxes of a stack. They stand at different places of their numbers: turned round first.
    4. Where it has one place left in a box, it stands."""
    S = 8 * size
    D = 16 * size
    one = (1 << S) - 1
    two = (1 << D) - 1
    for e, o in zip(state, placed):
        X, Y, Z = o
        # taken ^ placed: in a box without the digit, where another one stands; in a box with it, where none stands, and
        # there it is out as well. Its own cell stays, and where another one stands it is out already.
        a, b, c, d, f, g, h, i, j, k, l, m, q, r, s, t, u, v, w, x, y, z, A, B, C, G, H = [
            x | y ^ z for x, y, z in zip(e, taken, (X, X, X, X, X, X, X, X, X, Y, Y, Y, Y, Y, Y, Y, Y, Y,
                                                     Z, Z, Z, Z, Z, Z, Z, Z, Z))]
        n0 = a & b & c; n1 = d & f & g; n2 = h & i & j
        n3 = k & l & m; n4 = q & r & s; n5 = t & u & v
        n6 = w & x & y; n7 = z & A & B; n8 = C & G & H
        # the six ways to give the three lines to the three boxes, 1 where a way is closed; a line of a box is on two
        E = n0 | n4 | n8; F = n1 | n5 | n6; I = n2 | n3 | n7
        J = n0 | n5 | n7; K = n1 | n3 | n8; L = n2 | n4 | n6
        p = E & J; a |= p; b |= p; c |= p
        p = F & K; d |= p; f |= p; g |= p
        p = I & L; h |= p; i |= p; j |= p
        p = I & K; k |= p; l |= p; m |= p
        p = E & L; q |= p; r |= p; s |= p
        p = F & J; t |= p; u |= p; v |= p
        p = F & L; w |= p; x |= p; y |= p
        p = I & J; z |= p; A |= p; B |= p
        p = E & K; C |= p; G |= p; H |= p
        n0 = a & d & h; n1 = b & f & i; n2 = c & g & j
        n3 = k & q & t; n4 = l & r & u; n5 = m & s & v
        n6 = w & z & C; n7 = x & A & G; n8 = y & B & H
        n3 = (n3 & two) << S | n3 >> D; n4 = (n4 & two) << S | n4 >> D; n5 = (n5 & two) << S | n5 >> D
        n6 = (n6 & one) << D | n6 >> S; n7 = (n7 & one) << D | n7 >> S; n8 = (n8 & one) << D | n8 >> S
        E = n0 | n4 | n8; F = n1 | n5 | n6; I = n2 | n3 | n7
        J = n0 | n5 | n7; K = n1 | n3 | n8; L = n2 | n4 | n6
        p = E & J; a |= p; d |= p; h |= p
        p = F & K; b |= p; f |= p; i |= p
        p = I & L; c |= p; g |= p; j |= p
        p = I & K; p = (p & one) << D | p >> S; k |= p; q |= p; t |= p
        p = E & L; p = (p & one) << D | p >> S; l |= p; r |= p; u |= p
        p = F & J; p = (p & one) << D | p >> S; m |= p; s |= p; v |= p
        p = F & L; p = (p & two) << S | p >> D; w |= p; z |= p; C |= p
        p = I & J; p = (p & two) << S | p >> D; x |= p; A |= p; G |= p
        p = E & K; p = (p & two) << S | p >> D; y |= p; B |= p; H |= p
        e[:] = a, b, c, d, f, g, h, i, j, k, l, m, q, r, s, t, u, v, w, x, y, z, A, B, C, G, H
        X = several(a, b, c, d, f, g, h, i, j, full) ^ full
        Y = several(k, l, m, q, r, s, t, u, v, full) ^ full
        Z = several(w, x, y, z, A, B, C, G, H, full) ^ full
        o[:] = X, Y, Z
        # placed and not ruled out: (z | y) ^ y, without an AND
        taken[:] = [x | (z | y) ^ y for x, y, z in zip(taken, e, (X, X, X, X, X, X, X, X, X, Y, Y, Y, Y, Y, Y, Y, Y, Y,
                                                                 Z, Z, Z, Z, Z, Z, Z, Z, Z))]


def sweep_nine(state, placed, taken, size, full):
    """The same steps with nine boxes in a number, band after band: now both kinds of lines need the numbers turned."""
    S = 8 * size
    one = (1 << S) - 1
    first = one | one << 3 * S | one << 6 * S          # the first box of each band
    both = first | first << S                          # the first two
    three = (1 << 3 * S) - 1
    six = (1 << 6 * S) - 1
    D = 2 * S
    T = 3 * S
    W = 6 * S
    for e, o in zip(state, placed):
        x, = o
        a, b, c, d, f, g, h, i, j = [y | z ^ x for y, z in zip(e, taken)]
        # the three lines of each box, out or not: as the next box of the band sees them, and as the one after
        n = a & b & c, d & f & g, h & i & j
        k, l, m = [(x & both) << S | x >> D & first for x in n]
        q, r, s = [x >> S & both | (x & first) << D for x in n]
        p = (l | s) & (m | r); a |= p; b |= p; c |= p
        p = (k | s) & (m | q); d |= p; f |= p; g |= p
        p = (k | r) & (l | q); h |= p; i |= p; j |= p
        n = a & d & h, b & f & i, c & g & j
        k, l, m = [(x & six) << T | x >> W for x in n]
        q, r, s = [x >> T | (x & three) << W for x in n]
        p = (l | s) & (m | r); a |= p; d |= p; h |= p
        p = (k | s) & (m | q); b |= p; f |= p; i |= p
        p = (k | r) & (l | q); c |= p; g |= p; j |= p
        e[:] = a, b, c, d, f, g, h, i, j
        o[0] = x = several(a, b, c, d, f, g, h, i, j, full) ^ full
        taken[:] = [z | (x | y) ^ y for y, z in zip(e, taken)]


def fold(x, size, wide):
    """The bits that any box of a number has."""
    if wide > 3:
        x |= x >> 24 * size | x >> 48 * size
    return (x | x >> 8 * size | x >> 16 * size) & (1 << 8 * size) - 1


def full_lines(state, step):
    """Three cells of a line in a box hold three digits: where three digits are sure to stand there, all others are out.
    Only for three boxes in a number. step: 1 for the lines, 3 for the columns of a box."""
    for p in range(0, 27, 9):
        lines = [range(p + q * (4 - step), p + q * (4 - step) + 3 * step, step) for q in range(3)]
        sure = []
        for e in state:
            x, y, z = [e[i] & e[j] & e[k] for i, j, k in lines]
            sure.append((y & z, x & z, x & y))         # out in both other lines
        for line, digits in zip(lines, zip(*sure)):
            a, b, c, d, e, f, g, h, i = digits
            x = a ^ b; m = a ^ (x & (a ^ c)); a = x ^ c
            x = d ^ e; m |= d ^ (x & (d ^ f)); d = x ^ f
            x = g ^ h; m |= g ^ (x & (g ^ i)); g = x ^ i
            x = a ^ d
            m = (x ^ g) & (m | a ^ (x & (a ^ g)))      # three are; more only in a puzzle without a solution
            for e, x in zip(state, digits):
                x = (m | x) ^ x
                for i in line:
                    e[i] |= x


def settle(state, placed, taken, size, turns, wide):
    """Returns which puzzles had an open cell before the last sweep. A grid that was full then, has no cell without a
    digit now and lacks no digit (write() looks) is a solution: the last sweep saw every line, column and box."""
    full = (1 << 8 * wide * size) - 1
    step = sweep if wide == 3 else sweep_nine
    more = [x ^ full for x in taken]                   # nothing is ruled out yet in a blank: no need to count
    for left in range(turns, 0, -1):
        if left < turns:
            if turns == FIRST and left == TRIOS:
                full_lines(state, 1)
                full_lines(state, 3)
            more = [several(*x, full) for x in zip(*state)]
            cells(state, more)                         # before the first turn begin() has done it
        step(state, placed, taken, size, full)
    for e, o in zip(state, placed):
        e[:] = [x | t ^ o[p // 9] for p, (x, t) in enumerate(zip(e, taken))]
    some = 0
    for x in more:
        some |= x
    return fold(some, size, wide)


def linked(state, none, group, full):
    """Of the nine numbers of a group the cells with two digits left that share one of them with such a cell of the same
    line in another box. A guess there settles the other cell too. Lines need no turning: the three boxes of a band stand
    at the same place of their numbers. none: 0 where a cell has two digits left."""
    first = 9 * group
    k, l, m = range(first, first + 9, 3)
    q, r, t = range((first + 9) % 27, (first + 9) % 27 + 9, 3)
    u, v, w = range((first + 18) % 27, (first + 18) % 27 + 9, 3)
    none = none[first:] + none[:first]
    N, O, P, Q, R, T, U, V, W = none[:9]
    A, B, C, D, E, F, G, H, I, J, K, L, M, X, Y, Z, n0, n1 = none[9:]
    a = b = c = d = f = g = h = i = j = 0
    for e in state:
        # o: 0 where one of the six cells in the other two boxes has two digits left, this one among them
        o = (e[q] | A) & (e[q + 1] | B) & (e[q + 2] | C) & (e[u] | J) & (e[u + 1] | K) & (e[u + 2] | L)
        a |= (e[k] | N | o) ^ full; b |= (e[k + 1] | O | o) ^ full; c |= (e[k + 2] | P | o) ^ full
        o = (e[r] | D) & (e[r + 1] | E) & (e[r + 2] | F) & (e[v] | M) & (e[v + 1] | X) & (e[v + 2] | Y)
        d |= (e[l] | Q | o) ^ full; f |= (e[l + 1] | R | o) ^ full; g |= (e[l + 2] | T | o) ^ full
        o = (e[t] | G) & (e[t + 1] | H) & (e[t + 2] | I) & (e[w] | Z) & (e[w + 1] | n0) & (e[w + 2] | n1)
        h |= (e[m] | U | o) ^ full; i |= (e[m + 1] | V | o) ^ full; j |= (e[m + 2] | W | o) ^ full
    return a, b, c, d, f, g, h, i, j


def write(state, size, start, order, wide, text, rooms):
    """The grids as text: a known digit, 0 for a cell with more than one left, and in one cell with two digits left,
    if there is one, both: 0x30 + the lower one + 16 * the other, added without carry. Returned: which puzzles are
    solved, which cannot be, and which got no such cell. The search for the cell begins somewhere else with another
    start.
    text: lines of 81 digits to write the grids into, a line for each puzzle. If None, they go into rooms: eight views of
    82 * size bytes or more, one for each bit of a byte, that hold the lines upright: line t is every size-th character
    from t on. Most lines are never asked for, and need not be put together."""
    full = (1 << 8 * wide * size) - 1
    known = []
    pairs = []
    some = 0
    bad = 0
    for a, b, c, d, e, f, g, h, i in zip(*state):
        n = b ^ full; x = a ^ n; m = b ^ (x | n ^ c); a = x ^ c
        n = e ^ full; x = d ^ n; o = e ^ (x | n ^ f); d = x ^ f
        n = h ^ full; x = g ^ n; p = h ^ (x | n ^ i); g = x ^ i
        n = d ^ full; x = a ^ n; q = n ^ (x | n ^ g); odd = x ^ g ^ full      # an odd number of digits left
        x = m ^ o; y = p ^ q
        more = m | o | p | q
        some |= more
        bad |= (more | odd) ^ full
        known.append(more ^ full)
        # two left: no odd one, and one of the four majorities, not three
        pairs.append(odd | (x ^ y ^ full) | m & o | p & q)             # 0 where two are left
    # A full grid in which a digit has no place in one box is no solution. One box is enough: if it stood in another,
    # the last sweep would have left a cell of that line of boxes without a digit.
    for a, b, c, d, e, f, g, h, i, *_ in state:
        bad |= a & b & c & d & e & f & g & h & i
    s = 8 * size
    one = (1 << s) - 1
    solved = fold(some, size, wide) ^ one
    bad = fold(bad, size, wide)
    todo = one ^ solved
    # The three cells of a number one after the other: soon every puzzle has its cell, and later numbers have none.
    where = [0] * (81 // wide)
    if wide > 3:
        pairs = [(x ^ full).to_bytes(9 * size, 'little') for x in pairs]
        for p in range(81):
            # the cells in the same order as with three boxes: guesses close together would solve less
            p, i = divmod(p, 3)
            g, p = divmod((10 * p + start) % 27, 9)
            k = 3 * i + (i + g) % 3
            a = number(pairs[p][k * size:k * size + size], 'little') & todo
            if a:
                todo ^= a
                where[p] |= a << k * s
                if not todo:
                    break
    else:
        # first the linked cells of one group, another one each round, then any cell with two digits left
        group = start % 3
        good = linked(state, pairs, group, full)
        for p, x in [((4 * p + start) % 9, good) for p in range(9)] + [((10 * p + start) % 27, 0) for p in range(27)]:
            if x:
                x = good[p]
                p += 9 * group
            else:
                x = pairs[p] ^ full
            x = x.to_bytes(3 * size, 'little')
            for k in 0, 1, 2:
                a = number(x[k * size:k * size + size], 'little') & todo
                todo ^= a
                where[p] |= a << k * s
            if not todo:
                break
    ones = number(b'\1' * (wide * size), 'little')
    fifteen = ones * 15
    m = ones * 0x33
    n5 = ones * 0x55
    top = ones * 48
    T = wide * size
    every = text is not None
    if not every:
        for t in rooms:
            t[81 * size:82 * size] = b'\n' * size
    p = 0
    for (a, b, c, d, e, f, g, h, i), k, w in zip(zip(*state), known, where):
        # the bits of all digits left, added without carry: where one is left, that digit
        y = f ^ g
        q = a ^ c ^ e ^ g ^ i ^ full; r = b ^ c ^ y; s = d ^ e ^ y; t = h ^ i
        two = 0, 0, 0, 0
        if w:
            k |= w
            # the bits of the lowest digit left; what they lack of the sum is the other one
            n = a                                      # not found yet
            b1 = (n | b) ^ b; n ^= b1
            x = (n | c) ^ c; n ^= x; b0 = (a ^ full) | x; b1 |= x
            b2 = x = (n | d) ^ d; n ^= x
            x = (n | e) ^ e; n ^= x; b0 |= x; b2 |= x
            x = (n | f) ^ f; n ^= x; b1 |= x; b2 |= x
            x = (n | g) ^ g; n ^= x; b0 |= x; b1 |= x; b2 |= x
            b3 = x = (n | h) ^ h; n ^= x
            x = (n | i) ^ i; b0 |= x; b3 |= x
            two = turn((q ^ b0) & w, (r ^ b1) & w, (s ^ b2) & w, (t ^ b3) & w, m, n5)
            q = b0; r = b1; s = b2; t = b3
        places = order[p:p + wide]
        p += wide
        for q, x, y in zip((0, 82, 164, 246), turn(q & k, r & k, s & k, t & k, m, n5), two):
            # each holds two puzzles in a byte: now one number a puzzle, with both digits in a byte
            t = (x >> 4 ^ y) & fifteen
            x = (x ^ t << 4 ^ top).to_bytes(T, 'little')
            y = (y ^ t ^ top).to_bytes(T, 'little')
            v = 0
            if every:
                x = bytearray(x)                       # a strided slice takes it without a copy
                y = bytearray(y)
                for i in places:
                    text[q + i::656] = x[v:v + size]
                    text[q + i + 328::656] = y[v:v + size]
                    v += size
            else:
                t = rooms[q // 82]
                u = rooms[q // 82 + 4]
                for i in places:
                    i *= size
                    t[i:i + size] = x[v:v + size]
                    u[i:i + size] = y[v:v + size]
                    v += size
    return solved, bad, todo


# For the characters that write() makes: the lower digit + 16 * the other one of a cell with two (else the same one).
BOTH = bytes([(v >> 4 ^ 3 or v % 16) << 4 | v % 16 for v in range(256)])
BITS = bytes.maketrans(b'01', b'\0\1')


def flags(bits):
    """A byte for each line, 1 where its bit is set. The number has one more bit set, above all others."""
    return bin(bits)[:2:-1].encode().translate(BITS)


def few(bits):
    """The places of the bits that are set, for a number with hardly any."""
    while bits:
        x = bits & -bits
        bits ^= x
        yield x.bit_length() - 1


def each_way(line):
    """The puzzle once for each digit that its first empty cell can take."""
    k = line.index(b'0')
    r = k // 9 * 9
    b = k // 27 * 27 + k % 9 // 3 * 3
    seen = line[r:r + 9] + line[k % 9:81:9] + line[b:b + 3] + line[b + 9:b + 12] + line[b + 18:b + 21]
    return [line[:k] + b'%d' % v + line[k + 1:] for v in range(1, 10) if 48 + v not in seen]


def solve(text, n):
    """Writes the solved grids over the puzzles: n lines of 81 digits in a bytearray, and full grids behind them up to a
    multiple of eight lines.

    Every table is dropped before the next large one is made. In a sandbox a page of memory used for the first time
    costs more than the work done on it, and how many there are is decided by the most memory held at one moment."""
    out = text
    whose = None                   # where the answer to each line goes; none yet: every line is a puzzle
    start = 7
    grids = [b'']                  # what the rounds after the first write into, the same memory each time
    rooms = None
    while n:
        size = (n + 7) // 8
        wide, order = (3, ORDER) if whose is None or n > FEW else (9, NINE)
        turns = FIRST if whose is None else LATER if wide == 3 else LAST + (n > MANY)
        away, free = read(text, size, whose is not None, order, wide)
        text = None
        full = (1 << 8 * wide * size) - 1
        placed = [begin(o, free, full) for o in away]
        state = away                                   # begin() has made it what is ruled out
        taken = [x ^ full for x in free]
        away = free = None
        some = settle(state, placed, taken, size, turns, wide)
        placed = taken = None
        last = 82 * size
        if whose is not None and len(grids[0]) < last:
            grids = rooms = None
            grids = [bytearray(last) for _ in range(8)]
            rooms = [*map(memoryview, grids)]
        solved, bad, stuck = write(state, size, start, order, wide, out if whose is None else None, rooms)
        state = None
        start += 31
        end = 1 << 8 * size
        if whose is None:
            go = solved ^ end - 1
            stuck &= go
            whose = [*compress(range(0, 82 * n, 82), flags(go ^ stuck | end))]
            # joined a few hundred at a time: so many single lines at once would need fresh memory
            lines = [b''.join([out[i:i + 82] for i in whose[j:j + 400]]) for j in range(0, len(whose), 400)]
            rare = [(82 * j, out[82 * j:82 * j + 82]) for j in few(stuck)]
        else:
            solved = (some | bad) ^ end - 1
            go = (solved | bad) ^ end - 1
            stuck &= go
            # read() put four lines into the low half of every eight bits, and once more, with the other guess, above
            parts = [*zip(grids, [whose[k::4] for k in range(4)] * 2, range(8))]
            done = set()
            sure = flags(solved | end)
            for text, w, k in parts:
                w = [*compress(w, sure[k::8])]
                done.update(w)
                for t, i in zip(compress(range(size), sure[k::8]), w):
                    out[i:i + 82] = text[t:last:size]
            # the other guess of a solved puzzle need not go on
            sure = flags(go ^ stuck | end)
            lines = []
            whose = []
            for text, w, k in parts:
                w = [*compress(w, sure[k::8])]
                text = b''.join([text[t:last:size] for t, i in zip(compress(range(size), sure[k::8]), w) if i not in done])
                if text:
                    lines.append(text)
                    whose += [i for i in w if i not in done]
            rare = [(parts[j & 7][1][j >> 3], bytes(parts[j & 7][0][j >> 3:last:size])) for j in few(stuck)]
            rare = [x for x in rare if x[0] not in done]
        for i, x in rare:
            # no cell with two digits left: one cell gets each digit that fits
            ways = each_way(x)
            # two ways to a line, an odd one with itself
            for x, y in zip(ways[::2], ways[1::2] + ways[-1:]):
                lines.append(bytes([v if v == w else v ^ (w & 15) << 4 for v, w in zip(x, y)]))
                whose.append(i)
        if not whose:
            break
        # the last line once more until the eight places of a byte are full: its answer is just written again
        fill = -len(whose) % 4
        whose += whose[-1:] * fill
        text = b''.join(lines + [lines[-1][-82:]] * fill)
        lines = parts = None
        text = text.translate(BOTH)
        n = 2 * len(whose)


def main():
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    target = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    for name in os.listdir(source):
        if name.endswith('.in'):
            f = os.open(source + '/' + name, os.O_RDONLY)
            length = os.fstat(f).st_size
            lines = (length + 1) // 82                 # the last line feed may be missing
            length = min(length, 82 * lines)
            text = bytearray((lines + 7) // 8 * 656)
            out = memoryview(text)[:length]
            done = 0
            while done < length:
                done += os.readv(f, [out[done:]])
            os.close(f)
            if lines:
                text[82 * lines - 1:] = b'\n' + FULL_GRID * (-lines % 8)
                solve(text, lines)
            f = os.open(target + '/' + name[:-3] + '.out', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
            while out:
                out = out[os.write(f, out):]
            os.close(f)


if __name__ == '__main__':
    main()
    os._exit(0)
