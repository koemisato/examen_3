#include <vector>
#include <string>
#include <sstream>
#include <cmath>
#include <iomanip>
#include <cctype>
#include <stdexcept>
#include <cstdlib>
#include <cstring>

using namespace std;

#ifdef _WIN32
#define EXPORTAR extern "C" __declspec(dllexport)
#else
#define EXPORTAR extern "C"
#endif

static string bufferSalida;

static double convertirDouble(const string& texto, const string& contexto) {
    if (texto.empty()) {
        throw runtime_error("Valor vacio en: " + contexto);
    }
    char* finPtr = NULL;
    double val = strtod(texto.c_str(), &finPtr);
    if (finPtr != texto.c_str() + texto.size() || !std::isfinite(val)) {
        throw runtime_error("Valor no numerico o no finito en: " + contexto);
    }
    return val;
}

static double extraerNumero(const string& json, const string& clave) {
    size_t pos = json.find("\"" + clave + "\"");
    if (pos == string::npos) {
        throw runtime_error("Falta la clave obligatoria en JSON: " + clave);
    }
    pos = json.find(":", pos);
    if (pos == string::npos) {
        throw runtime_error("Formato JSON invalido en clave: " + clave);
    }
    size_t inicio = json.find_first_not_of(" \t\r\n", pos + 1);
    if (inicio == string::npos) {
        throw runtime_error("Valor vacio en clave: " + clave);
    }
    size_t fin = json.find_first_of(",}\r\n \t", inicio);
    string numStr = json.substr(inicio, fin - inicio);
    return convertirDouble(numStr, clave);
}

static vector<vector<double> > extraerMatriz(const string& json) {
    size_t pos = json.find("\"matriz\"");
    if (pos == string::npos) {
        throw runtime_error("Falta la clave 'matriz' en el contrato JSON.");
    }
    size_t inicio = json.find('[', pos);
    if (inicio == string::npos) {
        throw runtime_error("Formato de matriz invalido.");
    }

    vector<vector<double> > matriz;
    size_t i = inicio + 1;
    int nivel = 1;
    vector<double> filaActual;
    string token;

    while (i < json.size() && nivel > 0) {
        char c = json[i];
        if (c == '[') {
            nivel++;
            if (nivel == 2) {
                filaActual.clear();
            }
        } else if (c == ']') {
            if (!token.empty()) {
                filaActual.push_back(convertirDouble(token, "matriz"));
                token.clear();
            }
            if (nivel == 2) {
                matriz.push_back(filaActual);
            }
            nivel--;
        } else if (c == ',' || isspace(static_cast<unsigned char>(c))) {
            if (!token.empty()) {
                filaActual.push_back(convertirDouble(token, "matriz"));
                token.clear();
            }
        } else {
            token += c;
        }
        i++;
    }

    if (nivel != 0) {
        throw runtime_error("Corchetes desbalanceados en la matriz JSON.");
    }
    return matriz;
}

EXPORTAR const char* calcular_consumo_json(const char* entrada_json) {
    try {
        if (entrada_json == NULL) {
            throw runtime_error("Entrada JSON nula.");
        }
        string contenido(entrada_json);
        double dt = extraerNumero(contenido, "dt");
        double tarifa = extraerNumero(contenido, "tarifa");
        vector<vector<double> > P = extraerMatriz(contenido);

        if (dt <= 0.0 || !std::isfinite(dt)) {
            throw runtime_error("El intervalo dt debe ser finito y estrictamente positivo (> 0 h).");
        }
        if (tarifa < 0.0 || !std::isfinite(tarifa)) {
            throw runtime_error("La tarifa c debe ser finita y mayor o igual que cero.");
        }
        if (P.empty() || P[0].empty()) {
            throw runtime_error("La seleccion esta vacia: se requiere al menos una fila y una columna.");
        }

        size_t filas = P.size();
        size_t cols = P[0].size();

        for (size_t i = 0; i < filas; ++i) {
            if (P[i].size() != cols) {
                throw runtime_error("Tabla no rectangular: todas las filas deben tener igual cantidad de equipos.");
            }
            for (size_t j = 0; j < cols; ++j) {
                if (P[i][j] < 0.0 || !std::isfinite(P[i][j])) {
                    throw runtime_error("Las potencias deben ser finitas y mayores o iguales que 0 W.");
                }
            }
        }

        vector<double> energiasEquipos(cols, 0.0);
        double energiaTotal = 0.0;
        for (size_t j = 0; j < cols; ++j) {
            double sumaPotenciaEquipo = 0.0;
            for (size_t i = 0; i < filas; ++i) {
                sumaPotenciaEquipo += P[i][j];
            }
            energiasEquipos[j] = (dt / 1000.0) * sumaPotenciaEquipo;
            energiaTotal += energiasEquipos[j];
        }

        double costoTotal = tarifa * energiaTotal;

        vector<double> potenciaPorIntervalo(filas, 0.0);
        for (size_t i = 0; i < filas; ++i) {
            double sumaFila = 0.0;
            for (size_t j = 0; j < cols; ++j) {
                sumaFila += P[i][j];
            }
            potenciaPorIntervalo[i] = sumaFila;
        }

        ostringstream out;
        out << fixed << setprecision(6);
        out << "{\n";
        out << "  \"ok\": true,\n";
        out << "  \"energias_equipos_kwh\": [";
        for (size_t j = 0; j < cols; ++j) {
            out << energiasEquipos[j] << (j + 1 < cols ? ", " : "");
        }
        out << "],\n";
        out << "  \"energia_total_kwh\": " << energiaTotal << ",\n";
        out << "  \"costo_cop\": " << costoTotal << ",\n";
        out << "  \"potencia_intervalo_w\": [";
        for (size_t i = 0; i < filas; ++i) {
            out << potenciaPorIntervalo[i] << (i + 1 < filas ? ", " : "");
        }
        out << "]\n";
        out << "}\n";

        bufferSalida = out.str();
        return bufferSalida.c_str();

    } catch (const exception& ex) {
        ostringstream err;
        err << "{\n  \"ok\": false,\n  \"error\": \"" << ex.what() << "\"\n}\n";
        bufferSalida = err.str();
        return bufferSalida.c_str();
    }
}