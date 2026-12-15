from boardgame_starter import GameBoard, GameState
import json
"""Innehåller alla funktioner som hanterar json, dvs kovertera json strängar och spara/ läsa 
till/från filer"""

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