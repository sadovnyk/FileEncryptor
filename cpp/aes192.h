#pragma once
#include <cstdint>
namespace AES192 {

    constexpr int BLOCK_SIZE = 16;       // розмір блока, байтів
    constexpr int KEY_SIZE = 24;         // 192-бітний ключ, байтів
    constexpr int ROUNDS = 12;           // кількість раундів AES-192
    constexpr int ROUND_KEY_SIZE = 208;  // 13 раундових ключів по 16 байтів

    // Розгортання ключа: 13 раундових ключів AES-192.
    void KeyExpansion(
        const uint8_t key[KEY_SIZE],
        uint8_t roundKeys[ROUND_KEY_SIZE]
    );

    // Зашифрування одного блока (16 байтів).
    void EncryptBlock(
        const uint8_t input[BLOCK_SIZE],
        uint8_t output[BLOCK_SIZE],
        const uint8_t roundKeys[ROUND_KEY_SIZE]
    );
}