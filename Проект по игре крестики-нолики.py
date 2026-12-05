import os
import time
import random


def show(field):
    emojis = {0: '⬜', 1: '❌', 2: '⭕'}
    for row in field:
        print(''.join(emojis[el] for el in row))

first_time = True
def ask_for_game():
    global first_time
    if first_time:
        print('Начинаем играть...')
    greetings = (['Здравствуйте! Не желаете ли сыграть?', 'Доброго времени суток! Хотите поиграть?', 'Привет! Как насчет игры?'],
                 ['Сыграем еще разок?', 'Хотите еще сыграть?', 'Желаете еще раз?'])
    if first_time:
        print(random.choice(greetings[0]))
        first_time = False
    else:
        print(random.choice(greetings[1]))
    while True:
        answer = input()
        if answer.lower() == 'да':
            return True
        elif answer.lower() == 'нет':
            return False
        else:
            print('Некорректный ответ. Напишите "да" или "нет"')
            continue

def who_goes_first():
    print('Кто будет ходить первым?')
    while True:
        print("Введи '0', если первым ходит пользователь, или '1' — если компьютер")
        raw = input()
        if raw == '0':
            return 'пользователь'
        elif raw == '1':
            return 'компьютер'
        print('Некорректный ввод. Введите 0 или 1')

def clear_console():
    if os.name == 'nt':
        os.system('cls')
    else:
        os.system('clear')

def get_user_move(field):
    while True:
        raw_row = input('Введите номер ряда: ')
        raw_col = input('Введите номер столбца: ')
        if not (raw_row.isdigit() and raw_col.isdigit()):
            print('Некорректный ввод: номера ряда и столбца от 0 до 2.')
            continue
        row, col = int(raw_row), int(raw_col)
        if not (0 <= row < 3 and 0 <= col < 3):
            print('Некорректный ввод: номера ряда и столбца от 0 до 2.')
            continue
        if field[row][col] != 0:
            print('Клетка уже занята. Выберите другую.')
            continue
        return (row, col)

def get_computer_move(field):
    free_cells = [(i, j) for i in range(3) for j in range(3) if field[i][j] == 0]
    return random.choice(free_cells)

def check_result(field):
    for i in range(3):
        if field[i][0] == field[i][1] == field[i][2] != 0:
            return field[i][0]
    for j in range(3):
        if field[0][j] == field[1][j] == field[2][j] != 0:
            return field[0][j]
    if field[0][0] == field[1][1] == field[2][2] != 0:
        return field[0][0]
    if field[0][2] == field[1][1] == field[2][0] != 0:
        return field[0][2]
    for row in field:
        for col in row:
            if col == 0:
                return None
    return 'ничья'

def main_game():
    while ask_for_game():
        field = [[0, 0, 0],
                 [0, 0, 0],
                 [0, 0, 0]]
        first_move = who_goes_first()
        if first_move == 'пользователь':
            user_num, computer_num = 1, 2
        else:
            user_num, computer_num = 2, 1
        cur_move = first_move
        clear_console()
        while True:
            show(field)
            if cur_move == 'пользователь':
                row, col = get_user_move(field)
                field[row][col] = user_num
                cur_move = 'компьютер'
            else:
                print('Компьютер думает...')
                time.sleep(1)
                row, col = get_computer_move(field)
                field[row][col] = computer_num
                cur_move = 'пользователь'
            clear_console()
            result = check_result(field)  
            if result is not None:
                show(field)
                if result == 'ничья':
                    print('Ничья.')
                elif result == user_num:
                    print('Вы победили!')
                else:
                    if result == 1:
                        print('Победили крестики.')
                    else:
                        print('Победили нолики.')
                    print('Вы проиграли.')
                break                        
    print('Пока!')
    print()

    
main_game()
        


    
    










































