#include <algorithm>
#include <cstring>
#include <stdexcept>
#include "ctr.h"
#include "aes192.h"

namespace CTR {

    constexpr uint64_t COUNTER_LIMIT = 1ULL << 32;

    void Process(
        const uint8_t* input,
        uint8_t* output,
        size_t length,
        const uint8_t key[AES192::KEY_SIZE],
        const uint8_t nonce[NONCE_SIZE],
        uint32_t counter
    ) {

        const uint64_t blocks =
            static_cast<uint64_t>(length / AES192::BLOCK_SIZE) +
            (length % AES192::BLOCK_SIZE != 0 ? 1ULL : 0ULL);

        if (blocks > COUNTER_LIMIT - counter) {
            throw std::invalid_argument(
                "CTR counter overflow"
            );
        }

        uint8_t roundKeys[AES192::ROUND_KEY_SIZE];
        AES192::KeyExpansion(key, roundKeys);

        uint8_t counterBlock[AES192::BLOCK_SIZE];
        std::memcpy(counterBlock, nonce, NONCE_SIZE);
        uint8_t keystream[AES192::BLOCK_SIZE];

        for (size_t offset = 0; offset < length; offset += AES192::BLOCK_SIZE) {

            counterBlock[12] =
                static_cast<uint8_t>(counter >> 24);
            counterBlock[13] =
                static_cast<uint8_t>(counter >> 16);
            counterBlock[14] =
                static_cast<uint8_t>(counter >> 8);
            counterBlock[15] =
                static_cast<uint8_t>(counter);

            AES192::EncryptBlock(
                counterBlock,
                keystream,
                roundKeys
            );

            size_t blockSize = std::min(
                static_cast<size_t>(AES192::BLOCK_SIZE),
                length - offset
            );
            for (size_t i = 0; i < blockSize; ++i) {
                output[offset + i] =
                    input[offset + i] ^ keystream[i];
            }

            ++counter;
        }

        std::memset(roundKeys, 0, sizeof(roundKeys));
        std::memset(keystream, 0, sizeof(keystream));
        std::memset(counterBlock, 0, sizeof(counterBlock));
    }

}
