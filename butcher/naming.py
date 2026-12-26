from unihttp_openapi_generator.ir.naming import to_snake_case

TYPES_PACKAGE = "maxo.types"
ENUMS_PACKAGE = "maxo.enums"


def module_stem(class_name: str) -> str:
    return to_snake_case(class_name)


def type_module(class_name: str) -> str:
    return f"{TYPES_PACKAGE}.{module_stem(class_name)}"


def enum_module(class_name: str) -> str:
    return f"{ENUMS_PACKAGE}.{module_stem(class_name)}"


def enum_member(value: str) -> str:
    return value.upper().replace("-", "_")


def discriminator_enum(base_name: str) -> str:
    return f"{base_name}Type"
