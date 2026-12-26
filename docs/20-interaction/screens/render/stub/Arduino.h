#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "Print.h"
#include <string>
#include <algorithm>

#define PROGMEM
#define pgm_read_byte(a) (*(const uint8_t*)(a))
#define pgm_read_word(a) (*(const uint16_t*)(a))
#define pgm_read_dword(a) (*(const uint32_t*)(a))
typedef bool boolean;
typedef uint8_t byte;
using std::min; using std::max;
#define _swap_int16_t(a, b) { int16_t t = a; a = b; b = t; }
class __FlashStringHelper;
class String : public std::string { public: using std::string::string; String(const char* s = "") : std::string(s) {} unsigned int length() const { return (unsigned)size(); } };
#define radians(d) ((d) * 0.017453292519943295)
#define degrees(r) ((r) * 57.29577951308232)
