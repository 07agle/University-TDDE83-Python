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
        
    return GameBoard(rows, cols,grid)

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
    if col >= game_state.gameboard.cols:
        return None
    for i in range(game_state.gameboard.rows-1, -1, -1):
        if not game_state.previous_moves.get((i, col)):
            game_state.previous_moves[(i, col)] = player
            game_state.gameboard.grid[i][col] = player
            game_state.last_move = (i, col)
            return i
    return None

game_state = new_game()

drop_piece(4, "O", game_state)
drop_piece(4, "O", game_state)
drop_piece(2, "X", game_state)
drop_piece(1, "X", game_state)
drop_piece(1, "O", game_state)
drop_piece(2, "X", game_state)
drop_piece(2, "O", game_state)
drop_piece(0, "X", game_state)
drop_piece(3, "X", game_state)




#print(game_state.gameboard)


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
    board_output += f" 1 2 3 4 5 6 7"
    return board_output 

print(format_board(game_state.gameboard))

def state_to_json(state: GameState) -> str:
    """Gör om hela speltillståndet till JSON-text som går att spara.

    JSON har inga tupler. Sparar ni dragen som tupler skrivs de som listor.

    Args:
        state: Spelet att spara.

    Returns:
        JSON-text med ett JSON-objekt, som state_from_json kan läsa tillbaka.

    Examples:
        >>> import json
        >>> state = new_game()
        >>> type(json.loads(state_to_json(state)))
        <class 'dict'>
        >>> json.loads(state_to_json(state)) != {}
        True
        >>> state_to_json(new_game(2, 3)) != state_to_json(new_game(3, 2))
        True
        >>> state_from_json(state_to_json(state)) == state
        True
    """
    previous_moves_list = []
    for key, value in state.previous_moves.items():
        tuple_list = []
        tuple_list.append(key[0])
        tuple_list.append(key[1])
        nested_list = []
        nested_list.append(tuple_list)
        nested_list.append(value)
        previous_moves_list.append(nested_list)

    last_move_list = []
    last_move_list.append(state.last_move[0])
    last_move_list.append(state.last_move[1])

    json_dict = {
        "rows" : state.gameboard.rows,
        "cols" : state.gameboard.cols,
        "grid" : state.gameboard.grid,
        "current_player" : state.current_player,
        "previous_moves" : previous_moves_list,
        "last_move" : last_move_list,
        "game_ended" : state.game_ended,
        "winner" : state.winner,    
        "win_condition" : state.win_condition
    }
    
    json_str = json.dumps(json_dict, ensure_ascii=True)

    return json_str

def json_to_file(json_str : str, filename : str) -> None:
    """Läser från en json till och konverterar till json str
    
    Args:
        json_str: En json string som respresenterar en gamestate
        filename: filens namn
        """
    with open(filename, "w", encoding="utf-8") as f:
        f.write(json_str)

def file_to_json(filename : str) -> str:
    """Läser från en json till och konverterar till json str

    Args:
        filename: filens namn
    
    Returns:
        En json string som respresenterar en gamestate
    """
    with open(filename, encoding="utf-8") as f:
        json_str_from_file = (f.read())
    return json_str_from_file
    
def state_from_json(json_text: str) -> GameState:
    """Återskapar ett speltillstånd ur text från state_to_json.

    Args:
        json_text: Text som state_to_json har skapat.

    Returns:
        Speltillståndet, likadant som när det sparades.
    """
    parsed = json.loads(json_text)

    previous_moves_dict = {}
    for move in parsed["previous_moves"]:
        for i in range(len(move)):
            tuple_coords = (move[0][0], move[0][1])
            previous_moves_dict[tuple_coords] = move[1]

    last_move = (parsed["last_move"][0], parsed["last_move"][1])
    
    game_board = GameBoard(int(parsed["rows"]), int(parsed["cols"]), parsed["grid"])
    game_state = GameState(game_board, parsed["current_player"], previous_moves_dict, last_move, parsed["game_ended"], parsed["winner"], parsed["win_condition"])
    
    return game_state

def checks_for_win(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit
    Return: 
        bool: False om ingen vunnit, True om vinnare finns"""

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_row_right = 0
    pieces_in_row_left = 0
    for i in range(game_state.win_condition):
        if game_state.previous_moves.get((last_move_row, last_move_col + i)) == game_state.current_player:
            pieces_in_row_right += 1
        else:
            break

    for i in range(game_state.win_condition):
        if i != 0: #För att inte räkna startbrickan 2 gånger
            if game_state.previous_moves.get((last_move_row, last_move_col - i)) == game_state.current_player: #Ändrade hör från '+' till '-i' för räknade bara ena sidan
                pieces_in_row_left += 1
            else:
                break
    pieces_in_row = pieces_in_row_right + pieces_in_row_left
    
    if pieces_in_row >= game_state.win_condition:
        return True
    else:
        return False

print(game_state.last_move)
print(checks_for_win(game_state), "row")

"""Hallå, jag testade lite och ungefär något sådanthär tänker jag mig... 
Just nu checkar den horisontellt om current_player (X) har vunnit och det verkar funka.
Jag vet inte om koden är bra eller så men det funkgerar, hoppas du fattar :P 

För vertikalt borde det gå att bara leta neråt så den är lättare.

För diagonalt så borde samma algortyhm fungera men man får bara ändra row och col :D



Ser bra ut!!

Fixade

"""

def checks_for_win_col(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit
    Return: 
        bool: False om ingen vunnit, True om vinnare finns"""

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_col_down = 0

    for i in range(game_state.win_condition):
        if game_state.previous_moves.get((last_move_row + i, last_move_col)) == game_state.current_player:
            pieces_in_col_down += 1
        else:
            break
    pieces_in_col = pieces_in_col_down
    
    if pieces_in_col >= game_state.win_condition:
        return True
    else:
        return False

drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
print(format_board(game_state.gameboard))

print(checks_for_win_col(game_state), "col")



def checks_for_win_diagonal_right_down(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit
    Return: 
        bool: False om ingen vunnit, True om vinnare finns"""

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_rowcol_up = 0
    pieces_in_rowcol_down = 0
    for i in range(game_state.win_condition):
        if game_state.previous_moves.get((last_move_row + i, last_move_col + i)) == game_state.current_player:
            pieces_in_rowcol_up += 1
        else:
            break

    for i in range(game_state.win_condition):
        if i != 0: #För att inte räkna startbrickan 2 gånger
            if game_state.previous_moves.get((last_move_row - i, last_move_col - i)) == game_state.current_player:
                pieces_in_rowcol_down += 1
            else:
                break
    pieces_in_col = pieces_in_rowcol_up + pieces_in_rowcol_down
    
    if pieces_in_col >= game_state.win_condition:
        return True
    else:
        return False



#Test för up_down


game_state3 = new_game()
drop_piece(6, "X", game_state3)
drop_piece(5, "O", game_state3)
drop_piece(5, "O", game_state3)
drop_piece(4, "O", game_state3)
drop_piece(4, "X", game_state3)
drop_piece(4, "X", game_state3)
drop_piece(3, "O", game_state3)
drop_piece(3, "X", game_state3)
drop_piece(3, "O", game_state3)
drop_piece(6, "X", game_state3)
drop_piece(3, "X", game_state3)
drop_piece(5, "X", game_state3)
drop_piece(4, "X", game_state3)
drop_piece(3, "X", game_state3)
print(format_board(game_state3.gameboard))
print(checks_for_win_diagonal_right_down(game_state3), "right_down")



def checks_for_win_diagonal_left_down(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit
    Return: 
        bool: False om ingen vunnit, True om vinnare finns"""

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_rowcol_up = 0
    pieces_in_rowcol_down = 0
    for i in range(game_state.win_condition):
        if game_state.previous_moves.get((last_move_row + i, last_move_col - i)) == game_state.current_player:
            pieces_in_rowcol_up += 1
        else:
            break

    for i in range(game_state.win_condition):
        if i != 0: #För att inte räkna startbrickan 2 gånger
            if game_state.previous_moves.get((last_move_row + i, last_move_col - i)) == game_state.current_player:
                pieces_in_rowcol_down += 1
            else:
                break
    pieces_in_col = pieces_in_rowcol_up + pieces_in_rowcol_down
    
    if pieces_in_col >= game_state.win_condition:
        return True
    else:
        return False


game_state2 = new_game()

drop_piece(0, "X", game_state2)
drop_piece(1, "O", game_state2)
drop_piece(1, "O", game_state2)
drop_piece(2, "O", game_state2)
drop_piece(2, "X", game_state2)
drop_piece(2, "X", game_state2)
drop_piece(3, "O", game_state2)
drop_piece(3, "X", game_state2)
drop_piece(3, "O", game_state2)
drop_piece(3, "X", game_state2)
drop_piece(0, "X", game_state2)
drop_piece(1, "X", game_state2)
drop_piece(2, "X", game_state2)
drop_piece(3, "X", game_state2)

print(format_board(game_state2.gameboard))


print(checks_for_win_diagonal_left_down(game_state2), "left_down")
