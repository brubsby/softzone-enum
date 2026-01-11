from pprint import pprint
from time import time
from typing import NamedTuple, Callable, Optional
from collections import namedtuple
from dict_hash import sha256

Orientation = int

class Block(NamedTuple):
    name: str
    # 0 is right, 1 is up, 2 is left, and 3 is down
    # every block is pointing right (ramp high right, stair high right, etc.)
    connections: list[Orientation]

BLOCKS = [
   Block("ramp1",   [0]),
   Block("ramp2",   [0,3]),
   Block("stair1",  [0]),
   Block("stair2",  [0,1]),
   Block("square",  [0,1,2]),
   Block("quarter", [0,1]),
]

class Coordinate(NamedTuple):
    x: int
    y: int

class Rectangle(NamedTuple):
    p1: Coordinate
    p2: Coordinate

class Position(NamedTuple):
    coordinate: Coordinate
    orientation: Orientation

class OrientedBlock(NamedTuple):
    block: Block
    orientation: Orientation

class PositionedBlock(NamedTuple):
    block: Block
    position: Position

State = dict[Coordinate, OrientedBlock]

class ScoredState(NamedTuple):
    state: State
    score: int

def block_to_char(oriented_block: OrientedBlock) -> str:
    block = oriented_block.block
    if block.name.startswith("square"):
        return "█"
    orientation = oriented_block.orientation
    if block.name.startswith("ramp"):
        return ">^<v"[orientation]
    if block.name.startswith("stair"):
        return "▐▀▌▄"[orientation]
    if block.name.startswith("quarter"):
        return "╚╝╗╔"[orientation]
    return " "

def add_coords(c1: Coordinate, c2: Coordinate) -> Coordinate:
    return Coordinate(c1.x + c2.x, c1.y + c2.y)

def get_coord_boundaries(state: State) -> Rectangle:
    min_x : int = 0
    min_y : int = 0
    max_x : int = 0
    max_y : int = 0
    coordinate: Coordinate
    for coordinate in state.keys():
        if coordinate.x < min_x:
            min_x = coordinate.x
        if coordinate.y < min_y:
            min_y = coordinate.y
        if coordinate.x > max_x:
            max_x = coordinate.x
        if coordinate.y > max_y:
            max_y = coordinate.y
    return Rectangle(Coordinate(min_x, min_y), Coordinate(max_x, max_y))

def normalize_coords(state: State) -> State:
    coordinate_boundaries: Rectangle = get_coord_boundaries(state)
    new_state = {}
    coordinate : Coordinate
    oriented_block : OrientedBlock
    for coordinate, oriented_block in state.items():
        new_state[add_coords(coordinate, coordinate_boundaries.p1)] = oriented_block
    return new_state

def state_to_str(state: State) -> str:
    coordinate_boundaries: Rectangle = get_coord_boundaries(state)
    return_chars = []
    for i in range(coordinate_boundaries.p1.y, coordinate_boundaries.p2.y+1):
        row = []
        for j in range(coordinate_boundaries.p1.x, coordinate_boundaries.p2.x+1):
            coordinate : Coordinate = Coordinate(j, i)
            if coordinate in state:
                row.append(block_to_char(state[coordinate]))
            else:
                row.append(" ")
        return_chars.append(row)
    return "\n".join("".join(inner) for inner in return_chars)

def score_to_glyph(score: int) -> str:
    if score == 0:
        return " "
    if score == -1:
        return "-"
    return str(score)

def state_to_scored_str(state: State) -> str:
    coordinate_boundaries: Rectangle = get_coord_boundaries(state)
    return_chars = []
    for i in range(coordinate_boundaries.p1.y-1, coordinate_boundaries.p2.y+2):
        row1 = []
        row2 = []
        for j in range(coordinate_boundaries.p1.x-1, coordinate_boundaries.p2.x+2):
            coordinate = Coordinate(j, i)
            coordinate2 = Coordinate(j+1, i)
            coordinate3 = Coordinate(j, i+1)
            if coordinate in state:
                row1.append(block_to_char(state[coordinate]))
            else:
                row1.append(" ")
            score1 = score_transition(state.get(coordinate), state.get(coordinate2))
            row1.append(score_to_glyph(score1))
            score2 = score_transition(state.get(coordinate), state.get(coordinate3), vertical=True)
            row2.append(score_to_glyph(score2) + " ")

        return_chars.append(row1)
        return_chars.append(row2)
    return "\n".join("".join(inner) for inner in return_chars)

def hash_canonical(solution: State):
    return sha256(solution)

def get_coord_offsets(positioned_block: PositionedBlock) -> list[Position]:
    connections = rotate_connections(positioned_block.block.connections, positioned_block.position.orientation)
    offsets: list[Position] = []
    for connection in connections:
       if connection == 0:
           offsets.append(Position(Coordinate(1,0),2))
       if connection == 1:
           offsets.append(Position(Coordinate(0,-1),3))
       if connection == 2:
           offsets.append(Position(Coordinate(-1,0),0))
       if connection == 3:
           offsets.append(Position(Coordinate(0,1),1))
    return offsets


# given a PositionedBlock, return the "connection slots" to it.
def get_ghost_positions(positioned_block: PositionedBlock) -> list[Position]:
    ghost_positions: list[Position] = []
    offsets : list[Position] = get_coord_offsets(positioned_block)
    for offset in offsets:
        ghost_positions.append(Position(Coordinate(
                positioned_block.position.coordinate.x + offset.coordinate.x,
                positioned_block.position.coordinate.y + offset.coordinate.y),
            offset.orientation))
    return ghost_positions


# position here being the direction to connect to the frontier
def get_frontier_positions(state: State) -> list[Position]:
    if not state:
        return [Position(Coordinate(0,0),0)]
    frontier_positions: list[Position] = []
    for coordinate, oriented_block in state.items():
        ghost_positions = get_ghost_positions(PositionedBlock(oriented_block.block, Position(coordinate, oriented_block.orientation)))
        for ghost_position in ghost_positions:
            if ghost_position.coordinate not in state:
                frontier_positions.append(ghost_position)
    return frontier_positions

def rotate_connections(connections: list[Orientation], rotation: Orientation) -> list[Orientation]:
    rotated_connections = []
    for connection in connections:
        rotated_connections.append((connection + rotation) % 4)
    return rotated_connections

def get_valid_orientations(ghost_position: Position, block: Block) -> list[Orientation]:
    valid_orientations = []
    for orientation in range(4):
        rotated_connections: list[Orientation] = rotate_connections(block.connections, orientation)
        if ghost_position.orientation in rotated_connections:
            valid_orientations.append(orientation)
    return valid_orientations

# grid read as the interaction between left and up 
# if they were placed at left and right respectively

#     <   ^   >   v   █   ╝   ╚   ╔   ╗   ▌   ▀   ▐   ▄   x
score_matrix = [
# >
    [ 1],
# ^
    [ 0,  0],
# <
    [-1,  0,  0],
# v
    [ 0,  0,  0,  0],
# █
    [ 2,  1, -1,  1,  1],
# ╚
    [-1,  0,  2,  0,  0,  0], 
# ╝
    [-1,  0,  0,  0,  0,  0,  0],
# ╗
    [-1,  0,  0,  0,  0,  0,  0,  0],
# ╔
    [-1,  0,  2,  0,  0,  0,  0,  0,  0],
# ▐
    [ 1,  0, -1,  0,  1,  0, -1, -1,  0,  1],
# ▀
    [ 1,  1, -1,  0,  1,  1,  0,  0,  0,  0,  1],
# ▌
    [-1,  0,  0,  0,  0,  0,  0,  0,  0, -1,  0,  0],
# ▄
    [ 1,  0, -1,  1,  1,  0,  0,  0,  1,  0,  1,  0,  1],
# x
    [-1,  0,  1,  0, -1, -1,  1,  1, -1, -1,  0,  1,  0,  0],
]

for i in range(0,len(score_matrix)):
    for j in range(i+1,len(score_matrix)):
        if len(score_matrix[i]) < j + 1:
            score_matrix[i].append(score_matrix[j][i])
    #print(len(score_matrix[i]))

#pprint(score_matrix)

# confusing rotation math to get the score matrix to be symmetric
def block_to_score_matrix_row(block: Optional[OrientedBlock], vertical: bool = False) -> int:
    if not block:
        return 13
    offset: int = block.orientation if not vertical else ((block.orientation + 1) % 4)
    if block.block.name.startswith("ramp"):
        return offset
    if block.block.name.startswith("square"):
        return 4
    if block.block.name.startswith("quarter"):
        return 5 + offset
    if block.block.name.startswith("stair"):
        return 9 + offset
    return 13

def block_to_score_matrix_column(block: Optional[OrientedBlock], vertical: bool = False) -> int:
    if not block:
        return 13
    offset: int = ((2 - block.orientation) % 4) if not vertical else ((2 - block.orientation - 1) % 4)
    if block.block.name.startswith("ramp"):
        return offset
    if block.block.name.startswith("square"):
        return 4
    if block.block.name.startswith("quarter"):
        # quarter blocks need a different reflection (swap 0<->1, 2<->3)
        rotated = block.orientation if not vertical else (block.orientation + 1) % 4
        return 5 + (rotated ^ 1)
    if block.block.name.startswith("stair"):
        return 9 + offset 
    return 13

def score_transition(block1: Optional[OrientedBlock], block2: Optional[OrientedBlock], vertical: bool = False) -> int:
    return score_matrix[block_to_score_matrix_row(block1, vertical)][block_to_score_matrix_column(block2, vertical)] 

def score_solution(solution: State) -> ScoredState:
    score = 0
    coordinate_boundaries: Rectangle = get_coord_boundaries(solution)
    for x in range(coordinate_boundaries.p1.x - 1, coordinate_boundaries.p2.x + 1):
        for y in range(coordinate_boundaries.p1.y, coordinate_boundaries.p2.y + 1):
            coord = Coordinate(x, y)
            coord2 = Coordinate(x + 1, y)
            score += score_transition(solution.get(coord), solution.get(coord2))
    for y in range(coordinate_boundaries.p1.y - 1, coordinate_boundaries.p2.y + 1):
        for x in range(coordinate_boundaries.p1.x, coordinate_boundaries.p2.x + 1):
            coord = Coordinate(x, y)
            coord2 = Coordinate(x, y + 1)
            score += score_transition(solution.get(coord), solution.get(coord2), vertical=True)
    return ScoredState(solution, score)

def recurse(solutions: list[ScoredState], hash_set: set[str], remaining_blocks: list[Block], state: State):
    # print("remaining blocks")
    # pprint(remaining_blocks)
    # print("state")
    # print(state_to_str(state))
    # print()

    if not remaining_blocks:
        solution_hash = hash_canonical(state)
        if not solution_hash in hash_set:
            hash_set.add(solution_hash)
            solutions.append(score_solution(state))
        return
    for frontier_position in get_frontier_positions(state):
        for i, block in enumerate(remaining_blocks):
            for orientation in get_valid_orientations(frontier_position, block):
                next_state : State = state.copy()
                next_remaining_blocks = remaining_blocks[:i] + remaining_blocks[i+1:]
                next_state[frontier_position.coordinate] = OrientedBlock(remaining_blocks[i], orientation)
                recurse(solutions, hash_set, next_remaining_blocks, next_state)

def main():
    start_time = time()
    solutions: list[ScoredState] = []
    canonical_hashes: set[str] = set()
    state: State = {Coordinate(0,0): OrientedBlock(BLOCKS[0], 0)}

    recurse(solutions, canonical_hashes, BLOCKS[1:], state)
    print(f"{len(solutions)} solutions")
    print(f"{time()-start_time} seconds elapsed")
    for solution in sorted(solutions, key=lambda x: x.score, reverse=True):
        print(solution.score)
        print(state_to_scored_str(solution.state))
        print()
 
if __name__ == "__main__":
    main()
