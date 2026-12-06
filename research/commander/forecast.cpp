#include <array>
#include <cmath>
#include <iostream>
#include <stdexcept>

double brier(const std::array<double,4>& p, const std::array<int,4>& y) {
    double sum = 0;
    for (size_t i = 0; i < p.size(); ++i) {
        if (!std::isfinite(p[i]) || p[i] < 0 || p[i] > 1 || (y[i] != 0 && y[i] != 1))
            throw std::invalid_argument("invalid observation");
        double residual = p[i] - y[i];
        sum += residual * residual;
    }
    return sum / p.size();
}
int main() {
    const std::array<double,4> p = {.25,.25,.75,.75};
    std::cout << "{\"A\":" << brier(p,{0,1,1,1}) << ",\"B\":" << brier(p,{1,1,0,1}) << "}\n";
}
