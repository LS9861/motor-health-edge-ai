import numpy as np
# Load the true training stats
m = np.load("data/processed/train_mean.npy")
s = np.load("data/processed/train_std.npy")
print("train_mean:", m)
print("train_std :", s)