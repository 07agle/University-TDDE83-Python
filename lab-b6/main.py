from boardgame_starter import GameState, GameBoard, new_game, drop_piece, format_board
from check_for_win_algoritmer import check_win_main, check_for_draw
from io_utils import state_from_json, state_to_json, file_to_json, json_to_file
import json

def main():
    start_game_awnser = input("Vill du starta ett spel? (ja/nej): ")
    file_game_awnser = input("Vill du starta ett spel från en fil? (ja/nej): ")

    if start_game_awnser.strip().lower() == "ja": # startar omsvaret ja

        if file_game_awnser.strip().lower() != "ja": # dvs går igenom om de inte vill använda en fil
            while True: #Ser till så att man skriver giltliga tal till inmatningen
                rows = int(input("Hur många rader(standard = 6): "))
                cols = int(input("Hur många kolumner(standard = 7): "))
                win_condition = int(input("Hur många i rad ska vara en vinst(standard = 4): "))
                if rows <= 0 or cols <= 0 or win_condition <= 0:
                    print("Alla inmatningar måste vara större än 0. Testa igen!")
                    continue
                break

            game_state = new_game(rows, cols) # skapar nytt spel med rows/cols och lägger till win_condition
            game_state.win_condition = win_condition 

        else: # om de vill använda en fil
            filename_1 = input("Vad heter filen(utan .json)?: ").strip().lower() + ".json"
            json_str = file_to_json(filename_1)
            game_state = state_from_json(json_str)

        while not game_state.game_ended:
            print("Spelplanen: ")
            print(format_board(game_state.gameboard))
            print(f"Det är {game_state.current_player} tur.")

            # -1 för att det ska bli rätt index
            choosen_col = int(input(f"Vilken av kolumnerna väljer du?(1-{game_state.gameboard.cols}): ")) -1
            if choosen_col >= game_state.gameboard.cols or choosen_col < 0:
                continue

            undo_move = input("Vill du ångra ditt drag?(ja/nej): ")
            if undo_move.strip().lower() == "ja":
                continue # break för att starta om loopen om ja 
            #Ändrade till continue för att loopen inte ska startas om helt utan man ska försöka igen

            if drop_piece(choosen_col, game_state.current_player, game_state) is not None: #Kontrollerar så att det faktiskt släpps en pjäs

                game_state.game_ended = check_win_main(game_state)
                if game_state.game_ended:
                    # printar ut vem som vann och game boarden en sista gång
                    print(f"\n\n{game_state.current_player} vann!!")
                    print(format_board(game_state.gameboard))
                    game_state.winner = game_state.current_player
                    break # break för att inte byta spelare vid vinst

                game_state.game_ended = check_for_draw(game_state)
                if game_state.game_ended:
                    # printar ut oavgjort och game boarden en sista gång
                    print(f"\n\nDet blev oavgjort!!")
                    print(format_board(game_state.gameboard))
                    break # break för att inte byta spelare vid oavgjort

                #byter current player
                if game_state.current_player == 'X':
                    game_state.current_player = 'O'
                else: 
                    game_state.current_player = 'X'

        #kanske fråga om spara till json här?
        file_awnser = input(f"\nVill du spara ditt spel på en fil?(ja/nej): ")
        if file_awnser.strip().lower() == "ja":
            filename = input(f"\nVill du spara filen ska heta?: ").strip().lower() + ".json"

            json_str = state_to_json(game_state)
            json_to_file(json_str, filename)

            print(f"Filen är sparad som {filename}!")
        
        print(f"\nSpelet är nu avslutat.")






if __name__ == "__main__":
    main()
