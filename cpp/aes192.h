#pragma once
#include <cstdint>
namespace AES192 {

    constexpr int BLOCK_SIZE = 16;       // block size, bytes
    constexpr int KEY_SIZE = 24;         // 192-bit key, bytes
    constexpr int ROUNDS = 12;           // number of AES-192 rounds
    constexpr int ROUND_KEY_SIZE = 208;  // 13 round keys of 16 bytes each

    // Key expansion: 13 AES-192 round keys.
    void KeyExpansion(
        const uint8_t key[KEY_SIZE],
        uint8_t roundKeys[ROUND_KEY_SIZE]
    );

    // Encryption of a single block (16 bytes).
    void EncryptBlock(
        const uint8_t input[BLOCK_SIZE],
        uint8_t output[BLOCK_SIZE],
        const uint8_t roundKeys[ROUND_KEY_SIZE]
    );
}