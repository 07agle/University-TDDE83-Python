from check_for_win_algoritmer import *
from boardgame_starter import *
import pytest

"""Innehåller alla pytest funktioner för check_for_win_algoritmer modulen"""

@pytest.fixture
def standard_board() -> GameState:
    """Ett vanligt bräde med 7x6 och 4 i rad som krav för vinst"""
    return new_game()

@pytest.fixture
def smal_board_with_new_win_condition() -> GameState:
    """Ett litet bräde med 3x3 och 3 i rad som krav för vinst"""
    game_state = new_game(3, 3)
    game_state.win_condition = 3
    return game_state


def test_check_for_draw_smal_board(smal_board_with_new_win_condition: GameState) -> None:
    """Test som kontrollerar att det blir oavgjort, med ett litet bräde och endast 3 i rad för
    vinst"""
    game_state = smal_board_with_new_win_condition
    drop_piece(1, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(0, "X", game_state)
    drop_piece(0, "O", game_state)  
    drop_piece(2, "X", game_state)
    drop_piece(2, "X", game_state)  
    drop_piece(0, "O", game_state)  
    drop_piece(1, "X", game_state)
    drop_piece(2, "X", game_state) 


    assert check_for_draw(game_state) is True

def test_check_win_rowcol_standard_board(standard_board: GameState) -> None:
    """Test som kontrollerar att det blir vinst för row och inte för kolumn fuktionen, på ett
    bräde med standard storlek och 4 i rad för vinst"""
    game_state = standard_board
    drop_piece(0, "X", game_state)
    drop_piece(1, "X", game_state)
    drop_piece(2, "X", game_state)
    drop_piece(3, "X", game_state)    
    assert checks_for_win_row(game_state) is True
    assert checks_for_win_col(game_state) is False


def test_check_win_colrow_standard_board(standard_board: GameState) -> None:
    """Test som kontrollerar att det blir vinst för kolumn och inte för row fuktionen, på ett
        bräde med standard storlek och 4 i rad för vinst"""
    game_state = standard_board
    drop_piece(0, "X", game_state)
    drop_piece(0, "X", game_state)
    drop_piece(0, "X", game_state)
    drop_piece(0, "X", game_state)    
    assert checks_for_win_col(game_state) is True
    assert checks_for_win_row(game_state) is False

def test_check_win_rowcol_smal_board_new_condition(smal_board_with_new_win_condition: GameState) -> None:
    """Test som kontrollerar att det blir vinst för row och inte för kolumn fuktionen, på ett
        litet bräde med 3x3 och 3 i rad för vinst"""
    game_state = smal_board_with_new_win_condition
    drop_piece(0, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(2, "X", game_state)
    drop_piece(0, "X", game_state) 
    drop_piece(1, "X", game_state)
    drop_piece(2, "X", game_state) 
    assert checks_for_win_row(game_state) is True
    assert checks_for_win_col(game_state) is False


def test_check_win_colrow_smal_board_new_condition(smal_board_with_new_win_condition: GameState) -> None:
    """Test som kontrollerar att det blir vinst för kolumn och inte för row fuktionen, på ett
        litet bräde med 3x3 och 3 i rad för vinst"""
    game_state = smal_board_with_new_win_condition
    drop_piece(0, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(0, "X", game_state)
    drop_piece(0, "X", game_state)    
    assert checks_for_win_col(game_state) is True
    assert checks_for_win_row(game_state) is False

def test_check_win_diagonal_left_down_standard_board(standard_board: GameState) -> None:
    """Test som kontrollerar att det blir vinst för vänstra diagonalen och inte för högra diagonalen fuktionen, på ett
            bräde med standard storlek och 4 i rad för vinst"""
    game_state = standard_board
    drop_piece(0, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(1, "X", game_state)
    drop_piece(2, "O", game_state)
    drop_piece(2, "O", game_state)
    drop_piece(2, "X", game_state)
    drop_piece(3, "O", game_state)
    drop_piece(3, "O", game_state)
    drop_piece(3, "O", game_state)
    drop_piece(3, "X", game_state)

    assert checks_for_win_diagonal_left_down(game_state) is True
    assert checks_for_win_diagonal_right_down(game_state) is False
    
def test_check_win_diagonal_right_down_standard_board(standard_board: GameState) -> None:
    """Test som kontrollerar att det blir vinst för högra diagonalen och inte för vänstra diagonalen fuktionen, på ett
        bräde med standard storlek och 4 i rad för vinst"""
    game_state = standard_board
    drop_piece(3, "X", game_state)
    drop_piece(2, "O", game_state)
    drop_piece(2, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(1, "X", game_state)
    drop_piece(0, "O", game_state)
    drop_piece(0, "O", game_state)
    drop_piece(0, "O", game_state)
    drop_piece(0, "X", game_state)

    assert checks_for_win_diagonal_right_down(game_state) is True
    assert checks_for_win_diagonal_left_down(game_state) is False

def test_check_win_diagonal_left_down_small_board(smal_board_with_new_win_condition : GameState) -> None:
    """Test som kontrollerar att det blir vinst för vänstra diagonalen och inte för högra diagonalen fuktionen, på ett
        litet bräde med 3x3 och 3 i rad för vinst"""
    game_state = smal_board_with_new_win_condition
    drop_piece(0, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(1, "X", game_state)
    drop_piece(2, "O", game_state)
    drop_piece(2, "O", game_state)
    drop_piece(2, "X", game_state)

    assert checks_for_win_diagonal_left_down(game_state) is True
    assert checks_for_win_diagonal_right_down(game_state) is False

def test_check_win_diagonal_right_down_small_board(smal_board_with_new_win_condition : GameState) -> None:
    """Test som kontrollerar att det blir vinst för högra diagonalen och inte för vänstra diagonalen fuktionen, på ett
        litet bräde med 3x3 och 3 i rad för vinst"""
    game_state = smal_board_with_new_win_condition
    drop_piece(2, "X", game_state)
    drop_piece(1, "O", game_state)
    drop_piece(1, "X", game_state)
    drop_piece(0, "O", game_state)
    drop_piece(0, "O", game_state)
    drop_piece(0, "X", game_state)

    assert checks_for_win_diagonal_left_down(game_state) is False
    assert checks_for_win_diagonal_right_down(game_state) is True

def test_check_win_diagonal_right_down_col_win_on_same_piece(standard_board : GameState) -> None:
    """Testar om en bricka ger vinst på två sätt på ett standardbräde med 4 i rad för vinst"""
    game_state = standard_board
    drop_piece(3, "X", game_state)
    drop_piece(3, "X", game_state)
    drop_piece(3, "X", game_state)
    drop_piece(4, "O", game_state)
    drop_piece(4, "O", game_state)
    drop_piece(5, "O", game_state)
    drop_piece(4, "X", game_state)
    drop_piece(5, "X", game_state)
    drop_piece(6, "X", game_state)
    drop_piece(3, "X", game_state)

    assert checks_for_win_col(game_state) is True
    assert checks_for_win_diagonal_right_down(game_state) is True
    