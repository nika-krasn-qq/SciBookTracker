#include <cstdio>

int main() {
    int a = 0, b = 0;
    printf("%d, %d", a, b);
    /*
    std::cout << "Enter the number of data sets: ";
    int t;
    std::cin >> t;
    std::cout << "" << std::endl;
    while (t--) {
        int a, b;
        std::cin >> a >> b;
        int m = (a + b) / 2;
        std::string s = "";
        for (int index = 0; index < a + b; index++) {
            char l;
            std::cin >> l;
            s += l;
        }
        bool flag = true;
        if (a < 0 || b < 0 || (a + b) == 0 || (a == 1 && b == 0 && s == "1") || (a == 0 && b == 1 && s == "0") || (a % 2 == 1 && b % 2 == 1)) {
            flag = false;
        }
        for (int i = 0; i < m; i++) {
            if (s[i] == '?' && s[a + b - 1 - i] == '0') s[i] = '0';
            if (s[i] == '?' && s[a + b - 1 - i] == '1') s[i] = '1';
            if (s[i] == '0' && s[a + b - 1 - i] == '?') s[a + b - 1 - i] = '0';
            if (s[i] == '1' && s[a + b - 1 - i] == '?') s[a + b - 1 - i] = '1';
            if ((s[i] == '0' && s[a + b - 1 - i] == '1') || (s[i] == '1' && s[a + b - 1 - i] == '0')) flag = false;
        }
        int cnt0 = 0, cnt1 = 0;
        for (char c : s) {
            if (c == '0') cnt0++;
            if (c == '1') cnt1++;
        }
        for (int i = 0; i < m; i++) {
            if (s[i] == '?' && cnt0 < a - 1) {
                s[i] = '0';
                s[a + b - 1 - i] = '0';
                cnt0 += 2;
            }
            if (s[i] == '?' && cnt0 >= a - 1 && cnt1 < b - 1) {
                s[i] = '1';
                s[a + b - 1 - i] = '1';
                cnt1 += 2;
            }
        }
        if (s[m] == '?' && cnt0 < a && cnt1 == b) {
            s[m] = '0';
            cnt0++;
        }
        if (s[m] == '?' && cnt1 < b && cnt0 == a) {
            s[m] = '1';
            cnt1++;
        }
        if (flag && cnt0 == a && cnt1 == b) {
            std::cout << "Result: " << s << std::endl;
        } else {
            std::cout << -1 << std::endl;
        }
    }
    */
    return 0;
}
