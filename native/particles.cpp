// Integración en doble precisión. La semilla y los estados iniciales se comparten
// con NumPy. Las salidas son propiedad de Python y nunca se retienen punteros.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>
#include <utility>
#include <vector>

namespace py = pybind11;
namespace {
using Array = py::array_t<double, py::array::c_style | py::array::forcecast>;
using Vec = std::array<double, 3>;
using State = std::vector<Vec>;

void require(bool ok) {
    if (!ok) throw std::invalid_argument("Argumentos inválidos para la integración en C++.");
}

double squared(const Vec& v) {
    return v[0]*v[0] + v[1]*v[1] + v[2]*v[2];
}

Vec subtract(const Vec& a, const Vec& b) {
    return {a[0]-b[0], a[1]-b[1], a[2]-b[2]};
}

State read_state(const Array& a, int limit) {
    require(a.ndim() == 2 && a.shape(1) == 3 && a.shape(0) >= 2 && a.shape(0) <= limit);
    const auto src = a.unchecked<2>();
    State data(a.shape(0));
    for (size_t i = 0; i < data.size(); ++i) {
        data[i] = {src(i,0), src(i,1), src(i,2)};
        require(std::isfinite(squared(data[i])));
    }
    return data;
}

struct Trajectory {
    State pos, vel;
    int n, frames;
    std::vector<double> time;
    py::array_t<double> positions, velocities;

    Trajectory(const Array& x, const Array& v, const Array& t, int limit,
               double mass, double step)
        : pos(read_state(x, limit)), vel(read_state(v, limit)), n(static_cast<int>(pos.size())) {
        require(vel.size() == pos.size() && t.ndim() == 1 && t.size() >= 2 && t.size() <= 3000);
        require(mass > 0 && std::isfinite(mass) && step >= 0.0001 && step <= 0.05);
        frames = static_cast<int>(t.size());
        time.assign(t.data(), t.data() + frames);
        require(time.front() == 0 && time.back() <= 40);
        for (int i = 1; i < frames; ++i) require(time[i] > time[i-1]);
        positions = py::array_t<double>({frames, n, 3});
        velocities = py::array_t<double>({frames, n, 3});
        save(0);
    }

    void save(int frame) {
        auto* x = positions.mutable_data() + frame*n*3;
        auto* v = velocities.mutable_data() + frame*n*3;
        for (int i = 0; i < n; ++i) {
            std::copy_n(pos[i].data(), 3, x + 3*i);
            std::copy_n(vel[i].data(), 3, v + 3*i);
        }
    }
};

struct Walls {
    double impulse = 0;
    Vec momentum{};
    void reflect(Trajectory& s, double half, double mass) {
        for (int i = 0; i < s.n; ++i) {
            for (int k = 0; k < 3; ++k) {
                double& x = s.pos[i][k];
                if (std::abs(x) <= half) continue;
                double& v = s.vel[i][k];
                const double sign = x > 0 ? 1.0 : -1.0;
                x = 2*sign*half - x;
                if (sign*v > 0) {
                    momentum[k] += 2*mass*v;
                    impulse += 2*mass*std::abs(v);
                    v = -v;
                }
            }
        }
    }
};

bool collide(Trajectory& s, int i, int j, double diameter) {
    auto normal = subtract(s.pos[i], s.pos[j]);
    const double distance = std::sqrt(squared(normal));
    if (distance >= diameter) return false;
    if (distance > 1e-14) {
        for (auto& v : normal) v /= distance;
    } else {
        normal = {1., 0., 0.};
    }
    const auto dv = subtract(s.vel[i], s.vel[j]);
    const double approach = dv[0]*normal[0] + dv[1]*normal[1] + dv[2]*normal[2];
    for (int k = 0; k < 3; ++k) {
        if (approach < 0) {
            s.vel[i][k] -= approach*normal[k];
            s.vel[j][k] += approach*normal[k];
        }
        const double correction = 0.5*(diameter-distance+1e-12)*normal[k];
        s.pos[i][k] += correction;
        s.pos[j][k] -= correction;
    }
    return approach < 0;
}

py::tuple gas(const Array& x, const Array& v, const Array& t, double side,
              double radius, double mass, double step) {
    Trajectory s(x, v, t, 96, mass, step);
    require(side >= 0.5 && side <= 10 && radius >= 0.005 && radius < side/6);
    const double half = side/2 - radius;
    py::array_t<double> pressure(s.frames), impulse({s.frames, 3});
    py::array_t<std::int64_t> counts(s.frames);
    auto p = pressure.mutable_unchecked<1>();
    auto w = impulse.mutable_unchecked<2>();
    auto hits = counts.mutable_unchecked<1>();
    int steps = 0;
    {
        py::gil_scoped_release unlock;
        Walls walls;
        std::int64_t count = 0;
        std::vector<std::pair<int,int>> contacts;
        for (int f = 0; f < s.frames; ++f) {
            double left = f ? s.time[f]-s.time[f-1] : 0;
            while (left > 1e-13) {
                if (++steps > 100000000 / (s.n*s.n))
                    throw std::invalid_argument("Demasiados subpasos. Reduce velocidad, N o duración.");
                double vmax2 = 0;
                for (const auto& u : s.vel) vmax2 = std::max(vmax2, squared(u));
                const double dt = std::min({left, step, 0.3*radius/std::max(std::sqrt(vmax2), 1e-15)});
                for (int i = 0; i < s.n; ++i)
                    for (int k = 0; k < 3; ++k) s.pos[i][k] += dt*s.vel[i][k];
                // Congelar candidatos por pasada y conservar el orden i,j de NumPy.
                for (int pass = 0; pass < 2; ++pass) {
                    walls.reflect(s, half, mass);
                    contacts.clear();
                    for (int i = 0; i < s.n; ++i) {
                        for (int j = i+1; j < s.n; ++j) {
                            if (squared(subtract(s.pos[i], s.pos[j])) < 4*radius*radius)
                                contacts.emplace_back(i,j);
                        }
                    }
                    for (const auto& [i,j] : contacts) count += collide(s,i,j,2*radius);
                }
                walls.reflect(s, half, mass);
                left -= dt;
            }
            s.save(f);
            hits(f) = count;
            p(f) = f ? walls.impulse/(6*side*side*s.time[f]) : 0.;
            for (int k = 0; k < 3; ++k) w(f,k) = walls.momentum[k];
        }
    }
    return py::make_tuple(s.positions, s.velocities, pressure, counts, impulse, steps);
}

py::tuple cloud(const Array& x, const Array& v, const Array& t, const Array& charges,
                double mass, double coupling, double epsilon, bool electric,
                double step, int divisor) {
    Trajectory s(x, v, t, 128, mass, step);
    require(charges.ndim() == 1 && charges.size() == s.n && (divisor == 1 || divisor == 2));
    require(epsilon > 0 && std::isfinite(epsilon) && coupling > 0 && std::isfinite(coupling));
    require((std::ceil(s.time.back()/step) + s.frames)*s.n*s.n <= 100000000);
    std::vector<double> coefficients;
    for (int i = 0; i < s.n; ++i) {
        require(std::isfinite(charges.at(i)));
        for (int j = i+1; j < s.n; ++j)
            coefficients.push_back(electric ? coupling*charges.at(i)*charges.at(j)
                                            : -coupling*mass*mass);
    }
    py::array_t<double> potential(s.frames);
    auto U = potential.mutable_unchecked<1>();
    int steps = 0;
    {
        py::gil_scoped_release unlock;
        auto accelerate = [&](State& acc) {
            std::fill(acc.begin(), acc.end(), Vec{});
            double energy = 0;
            size_t pair = 0;
            for (int i = 0; i < s.n; ++i) {
                for (int j = i+1; j < s.n; ++j) {
                    const auto d = subtract(s.pos[i], s.pos[j]);
                    const double r2 = squared(d) + epsilon*epsilon;
                    const double u = coefficients[pair++] / std::sqrt(r2);
                    energy += u;
                    const double scale = u / (r2*mass);
                    for (int k = 0; k < 3; ++k) {
                        const double a = scale*d[k];
                        acc[i][k] += a;
                        acc[j][k] -= a;
                    }
                }
            }
            return energy;
        };
        State acc(s.n), next(s.n);
        U(0) = accelerate(acc);
        for (int f = 1; f < s.frames; ++f) {
            const double span = s.time[f]-s.time[f-1];
            const int substeps = std::max(1, static_cast<int>(std::ceil(span/step))) * divisor;
            const double dt = span/substeps;
            for (int sub = 0; sub < substeps; ++sub) {
                for (int i = 0; i < s.n; ++i)
                    for (int k = 0; k < 3; ++k)
                        s.pos[i][k] += dt*s.vel[i][k] + 0.5*dt*dt*acc[i][k];
                U(f) = accelerate(next);
                for (int i = 0; i < s.n; ++i)
                    for (int k = 0; k < 3; ++k)
                        s.vel[i][k] += 0.5*dt*(acc[i][k]+next[i][k]);
                acc.swap(next);
                ++steps;
            }
            s.save(f);
        }
    }
    return py::make_tuple(s.positions, s.velocities, potential, steps);
}
} // namespace

PYBIND11_MODULE(_dynamis_native, module) {
    module.attr("api_version") = 1;
    module.def("gas", &gas);
    module.def("cloud", &cloud);
}
