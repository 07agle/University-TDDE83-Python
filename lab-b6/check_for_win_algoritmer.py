from boardgame_starter import GameState, GameBoard, new_game, drop_piece, format_board


def checks_for_win_row(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit, för en row
    Return: 
        bool: False om ingen vunnit, True om vinnare finns
    >>> game_state = new_game()
    >>> drop_piece(0, "X", game_state)
    5
    >>> drop_piece(1, "X", game_state)
    5
    >>> drop_piece(2, "X", game_state)
    5
    >>> drop_piece(3, "X", game_state)
    5
    >>> checks_for_win_row(game_state)
    True
    """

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


"""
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

print(format_board(game_state.gameboard))

Test för checks_for_win_row
print(game_state.last_move)
print(checks_for_win_row(game_state), "row")
"""


def checks_for_win_col(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit, vertikalt/ för en kolumn
    Return: 
        bool: False om ingen vunnit, True om vinnare finns
        >>> game_state = new_game()
        >>> drop_piece(0, "X", game_state)
        5
        >>> drop_piece(0, "X", game_state)
        4
        >>> drop_piece(0, "X", game_state)
        3
        >>> drop_piece(0, "X", game_state)
        2
        >>> checks_for_win_col(game_state)
        True
        """

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_col_down = 0

    for i in range(game_state.win_condition): #behöver endast kolla nedåt så endast ett test krävs
        if game_state.previous_moves.get((last_move_row + i, last_move_col)) == game_state.current_player:
            pieces_in_col_down += 1
        else:
            break
    pieces_in_col = pieces_in_col_down
    
    if pieces_in_col >= game_state.win_condition:
        return True
    else:
        return False


"""
Test för checks_for_win_col
drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
drop_piece(6, "X", game_state)
print(format_board(game_state.gameboard))
print(checks_for_win_col(game_state), "col")
"""


def checks_for_win_diagonal_right_down(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit, åt höger diagonal nedåt
    Return: 
        bool: False om ingen vunnit, True om vinnare finns
    >>> game_state = new_game()
    >>> drop_piece(3, "X", game_state)
    5
    >>> drop_piece(2, "O", game_state)
    5
    >>> drop_piece(2, "X", game_state)
    4
    >>> drop_piece(1, "O", game_state)
    5
    >>> drop_piece(1, "O", game_state)
    4
    >>> drop_piece(1, "X", game_state)
    3
    >>> drop_piece(0, "O", game_state)
    5
    >>> drop_piece(0, "O", game_state)
    4
    >>> drop_piece(0, "O", game_state)
    3
    >>> drop_piece(0, "X", game_state)
    2
    >>> checks_for_win_diagonal_right_down(game_state)
    True
    """

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_rowcol_up = 0
    pieces_in_rowcol_down = 0
    for i in range(game_state.win_condition): # kollar uppåt genom "+i" på båda kordinater
        if game_state.previous_moves.get((last_move_row + i, last_move_col + i)) == game_state.current_player:
            pieces_in_rowcol_up += 1
        else:
            break

    for i in range(game_state.win_condition):# kollar nedåt genom "-i" på båda kordinater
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


"""
Test för right_down:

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
"""


def checks_for_win_diagonal_left_down(game_state: GameState)-> bool:
    """ Kollar efter om någon vunnit, åt vänster diagonal nedåt
    Return: 
        bool: False om ingen vunnit, True om vinnare finns
    >>> game_state = new_game()
    >>> drop_piece(0, "X", game_state)
    5
    >>> drop_piece(1, "O", game_state)
    5
    >>> drop_piece(1, "X", game_state)
    4
    >>> drop_piece(2, "O", game_state)
    5
    >>> drop_piece(2, "O", game_state)
    4
    >>> drop_piece(2, "X", game_state)
    3
    >>> drop_piece(3, "O", game_state)
    5
    >>> drop_piece(3, "O", game_state)
    4
    >>> drop_piece(3, "O", game_state)
    3
    >>> drop_piece(3, "X", game_state)
    2
    >>> checks_for_win_diagonal_left_down(game_state)
    True
    """

    last_move = game_state.last_move
    last_move_row = last_move[0]
    last_move_col = last_move[1]

    pieces_in_rowcol_up = 0
    pieces_in_rowcol_down = 0
    for i in range(game_state.win_condition):# kollar uppåt genom "+i" på ena och "-i" på andra kordinaten
        if game_state.previous_moves.get((last_move_row + i, last_move_col - i)) == game_state.current_player:
            pieces_in_rowcol_up += 1
        else:
            break

    for i in range(game_state.win_condition):# kollar uppåt genom "+i" på ena och "-i" på andra kordinaten
        if i != 0: #För att inte räkna startbrickan 2 gånger
            if game_state.previous_moves.get((last_move_row - i, last_move_col + i)) == game_state.current_player:
                pieces_in_rowcol_down += 1
            else:
                break
    pieces_in_col = pieces_in_rowcol_up + pieces_in_rowcol_down
    
    if pieces_in_col >= game_state.win_condition:
        return True
    else:
        return False



"""
#Test för checks_for_win_diagonal_left_down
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
"""

def check_win_main(gamestate: GameState) -> bool:
    """Använder alla fyra checkfunktioner för att se om någon vunnit
    Returns:
        bool: False om ingen vinnare, True om någon vann"""

    #if sats som går igenom om någon av check-funktionerna ger True
    if checks_for_win_row(gamestate) or \
    checks_for_win_col(gamestate) or \
    checks_for_win_diagonal_left_down(gamestate) or \
    checks_for_win_diagonal_right_down(gamestate):
        return True

    return False

#print(main(game_state2))

# Märkte att i kraven behövde vi en "draw" check med
def check_for_draw(gamestate: GameState) -> bool:
    """Kollar om det blivigt oavgjort
    Returns:
        bool: False om det inte är oavgjortm True om det är oavgjort
    """
    total_possitions = gamestate.gameboard.rows * gamestate.gameboard.cols #totala antaget möjliga platser på brädet
    if len(gamestate.previous_moves) == total_possitions:#kollar om previus moves dict:en är "full"
        return True
    return False

