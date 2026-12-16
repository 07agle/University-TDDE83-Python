"""Brädspel (Fyra i rad) – frivillig utdelad fil för slutprojektet.

GameBoard är densamma som i labbtexten. GameState har bara en docstring –
fälten väljer ni. Funktionerna är kontrakt: signatur och docstring finns,
men kropparna skriver ni. Funktionerna som letar efter fyra i rad, avgör
om planen är full och gör ett drag finns inte här; dem utformar ni själva,
enligt labbtexten.
Rad 0 är brädets översta rad, och en pjäs faller till den lägsta lediga
raden i sin kolumn.
"""

from dataclasses import dataclass, field
import json

@dataclass
class GameBoard:
    """Spelplanen."""

    rows: int
    cols: int
    grid: list[list[str]]  # " " för tom, "X"/"O" för spelare


@dataclass
class GameState:
    """Hela spelets tillstånd.

    Håller reda på spelplanen, vems tur det är, vilka drag som har gjorts,
    om spelet är slut och vem som i så fall vann. 
    """
    gameboard: GameBoard
    current_player: str = "X"
    previous_moves: dict[tuple[int, int], str]  = field(default_factory=dict)
    last_move : tuple[int, int] = (0, 0)
    game_ended: bool = False
    winner: str | None = None
    win_condition : int = 4

def create_board(rows: int = 6, cols: int = 7) -> GameBoard:
    """Skapar en tom spelplan.

    Args:
        rows: Antal rader.
        cols: Antal kolumner.

    Returns:
        En spelplan där varje ruta är " ".
    """
    grid = []

    for i in range(rows):
        row_list = []
        for m in range(cols):
            row_list.append(' ')
        grid.append(row_list)
        
    return GameBoard(rows, cols, grid)

def new_game(rows: int = 6, cols: int = 7) -> GameState:
    """Skapar ett nytt spel där "X" börjar.

    Args:
        rows: Antal rader.
        cols: Antal kolumner.

    Returns:
        Ett spel med tom plan, där inga drag är gjorda och ingen har vunnit.
    """

    gameboard = create_board(rows, cols)
    return GameState(gameboard)

def drop_piece(col: int, player: str, game_state : GameState) -> int | None:
    """Släpper en pjäs i en kolumn.

    Args:
        board: Spelplanen, som ändras om draget är tillåtet.
        col: Kolumnen, räknad från 0.
        player: "X" eller "O".

    Returns:
        Raden där pjäsen hamnade, eller None om kolumnen inte finns eller
        är full. Då ändras ingenting.

    Examples:
        >>> game_state = new_game(2, 3)
        >>> drop_piece(1, "X", game_state), drop_piece(1, "O", game_state)
        (1, 0)
        >>> drop_piece(1, "X", game_state) is None
        True
        >>> drop_piece(3, "X", game_state) is None
        True
    """
    if col >= game_state.gameboard.cols or col < 0:
        return None
    for i in range(game_state.gameboard.rows-1, -1, -1):
        if not game_state.previous_moves.get((i, col)):
            game_state.previous_moves[(i, col)] = player
            game_state.gameboard.grid[i][col] = player
            game_state.last_move = (i, col)
            return i
    return None

def format_board(board: GameBoard) -> str:
    """Gör om spelplanen till text att skriva ut i terminalen.

    Varje rad blir en textrad där rutorna skiljs åt av "|". Sista raden
    visar kolumnnumren räknade från 1.

    Args:
        board: Spelplanen.

    Returns:
        Texten, med raderna åtskilda av radbrytningar.
    """
    board_output = f""
    
    for i in range(len(board.grid)):
        for n in range(len(board.grid[i])):
            if n == 0:
                board_output += f"|{board.grid[i][n]}|" 
            else:
                board_output += f"{board.grid[i][n]}|" 
        board_output += f"\n"

    for i in range(board.cols):
        board_output += f" {i+1}"
    return board_output 

