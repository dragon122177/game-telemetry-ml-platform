from setuptools import Extension, setup

setup(
    ext_modules=[
        Extension(
            "astra_native",
            sources=["native/astra_native.c"],
            extra_compile_args=["-O3"],
        )
    ]
)
