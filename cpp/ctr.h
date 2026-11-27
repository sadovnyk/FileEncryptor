#pragma once
#include <cstddef>
#include <cstdint>
#include "aes192.h"

namespace CTR {
    constexpr int NONCE_SIZE = 12;
    void Process(
        const uint8_t* input,
        uint8_t* output,
        size_t length,
        const uint8_t key[AES192::KEY_SIZE],
        const uint8_t nonce[NONCE_SIZE],
        uint32_t counter = 0
    );
}
