from boardgame_starter import GameState, GameBoard, new_game, drop_piece, format_board
from check_for_win_algoritmer import check_win_main
from io_utils import state_from_json, state_to_json, file_to_json, json_to_file
import json

def main():
    new_game_awnser = input("Vill du starta ett nytt spel? (ja/nej): ")

    if new_game_awnser.strip().lower() == "ja":
        rows = int(input("Hur många rader(standard = 7): "))
        cols = int(input("Hur många kolumner(standard = 6): "))
        win_condition = int(input("Hur många i rad ska vara en vinst(standard = 4): "))

        game_state = new_game(rows, cols) # skapar nytt spel med rows/cols och lägger till win_condition
        game_state.win_condition = win_condition 

        while not game_state.game_ended:
            print("Spelplanen: ")
            print(format_board(game_state.gameboard))
            print(f"Det är {game_state.current_player} tur.")

            # -1 för att det ska bli rätt index
            choosen_col = int(input(f"Vilken av kolumnerna väljer du?(1-{game_state.gameboard.cols}): ")) -1

            undo_move = input("Vill du ångra ditt drag?(ja/nej): ")
            if undo_move.strip().lower() == "ja":
                break # break för att starta om loopen om ja

            drop_piece(choosen_col, game_state.current_player, game_state)
            game_state.game_ended = check_win_main(game_state)
            if game_state.game_ended:
                break # bryter loopen och kommer avsluta whilen pga att game_enden nu är True(och skippar så ej byter player)

            #byter current player
            if game_state.current_player == 'X':
                game_state.current_player = 'O'
            else: 
                game_state.current_player = 'X'

        # printar ut vem som vann och game boarden en sista gång
        print(f"{game_state.current_player} vann!!")
        print(format_board(game_state.gameboard))


        #kanske fråga om spara till json här?








if __name__ == "__main__":
    main()
