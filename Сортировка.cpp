#include <iostream>
#include <vector>
#include <algorithm>
using namespace std;

int main() {
    // Создаем вектор целых чисел
    vector<int> v = {5, 3, 7, 1, 9, 4, 6, 8, 2};

    // Выводим исходный вектор на экран
    cout << "Original vector: ";
    for (int x : v) {
        cout << x << " ";
    }
    cout << "\n";

    // Сортируем вектор по возрастанию с помощью sort
    sort(v.begin(), v.end());
    // Выводим отсортированный вектор на экран
    cout << "Sorted vector: ";
    for (int x : v) {
        cout << x << " ";
    }
    cout << "\n";

    // Сортируем вектор по убыванию с помощью sort и лямбда-функции
    sort(v.begin(), v.end(), [](int a, int b) { return a > b; });
    // Выводим отсортированный вектор на экран
    cout << "Sorted vector (descending): ";
    for (int x : v) {
        cout << x << " ";
    }
    cout << "\n";

    // Сортируем первые 5 элементов вектора по возрастанию с помощью partial_sort
    partial_sort(v.begin(), v.begin() + 5, v.end());
    // Выводим частично отсортированный вектор на экран
    cout << "Partially sorted vector: ";
    for (int x : v) {
        cout << x << " ";
    }
    cout << "\n";

    // Перемещаем 4-й элемент вектора на свое место с помощью nth_element
    nth_element(v.begin(), v.begin() + 3, v.end());
    // Выводим вектор с n-м элементом на своем месте на экран
    cout << "Vector with 4th element in place: ";
    for (int x : v) {
        cout << x << " ";
    }
    cout << "\n";

    return 0;
}
