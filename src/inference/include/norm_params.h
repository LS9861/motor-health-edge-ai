// src/inference/include/norm_params.h
//
// Auto-generated. DO NOT EDIT. Regenerate with:
//   python scripts/generate_norm_params.py
//
// Source: data/processed/train_mean.npy, train_std.npy
// Channels: [ax, ay, az, current_mA, rpm]  (voltage intentionally excluded)

#ifndef NORM_PARAMS_H
#define NORM_PARAMS_H

static const float NORM_MEAN[5] = {
    -1.108476f,  // ax
    0.004219f,  // ay
    10.510767f,  // az
    195.544495f,  // current_mA
    28.792034f,  // rpm
};

static const float NORM_STD[5] = {
    0.349322f,  // ax
    0.308669f,  // ay
    0.904570f,  // az
    99.463188f,  // current_mA
    2.552318f,  // rpm
};

#endif  // NORM_PARAMS_H
