#define PY_SSIZE_T_CLEAN
#include <Python.h>
#include <float.h>
#include <math.h>

static PyObject *window_stats(PyObject *self, PyObject *args) {
    (void)self;
    PyObject *input;
    if (!PyArg_ParseTuple(args, "O:window_stats", &input)) return NULL;
    PyObject *sequence = PySequence_Fast(input, "values must be iterable");
    if (sequence == NULL) return NULL;
    const Py_ssize_t count = PySequence_Fast_GET_SIZE(sequence);
    if (count == 0) {
        Py_DECREF(sequence);
        PyErr_SetString(PyExc_ValueError, "values must not be empty");
        return NULL;
    }
    double mean = 0.0, m2 = 0.0, minimum = DBL_MAX, maximum = -DBL_MAX;
    for (Py_ssize_t index = 0; index < count; index++) {
        const double value = PyFloat_AsDouble(PySequence_Fast_GET_ITEM(sequence, index));
        if (PyErr_Occurred()) { Py_DECREF(sequence); return NULL; }
        if (!isfinite(value)) {
            Py_DECREF(sequence);
            PyErr_SetString(PyExc_ValueError, "values must be finite");
            return NULL;
        }
        const double delta = value - mean;
        mean += delta / (double)(index + 1);
        m2 += delta * (value - mean);
        if (value < minimum) minimum = value;
        if (value > maximum) maximum = value;
    }
    Py_DECREF(sequence);
    const double variance = count > 1 ? m2 / (double)(count - 1) : 0.0;
    return Py_BuildValue("{s:n,s:d,s:d,s:d,s:d}", "count", count, "mean", mean,
                         "variance", variance, "min", minimum, "max", maximum);
}

static PyObject *feature_hash(PyObject *self, PyObject *args) {
    (void)self;
    const unsigned char *data;
    Py_ssize_t length;
    if (!PyArg_ParseTuple(args, "s#:feature_hash", &data, &length)) return NULL;
    unsigned long long hash = 14695981039346656037ULL;
    for (Py_ssize_t index = 0; index < length; index++) {
        hash ^= (unsigned long long)data[index];
        hash *= 1099511628211ULL;
    }
    return PyLong_FromUnsignedLongLong(hash);
}

static PyMethodDef methods[] = {
    {"window_stats", window_stats, METH_VARARGS, "Calculate streaming statistics."},
    {"feature_hash", feature_hash, METH_VARARGS, "Calculate an FNV-1a feature hash."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef module = {
    PyModuleDef_HEAD_INIT, "astra_native", "Native feature helpers.", -1, methods
};

PyMODINIT_FUNC PyInit_astra_native(void) { return PyModule_Create(&module); }
