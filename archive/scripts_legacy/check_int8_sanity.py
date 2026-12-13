import numpy as np
import tensorflow as tf

interp = tf.lite.Interpreter(model_path='models/tflite/v3_motor_health_int8.tflite')
interp.allocate_tensors()
inp = interp.get_input_details()[0]
out = interp.get_output_details()[0]
print("dtype:", inp['dtype'].__name__, "| shape:", inp['shape'])

for label, fill in [("zeros", 0.0), ("ones", 0.5), ("noise", None)]:
    if fill is not None:
        x = np.full(inp['shape'], fill, dtype=np.float32)
    else:
        x = np.random.randn(*inp['shape']).astype(np.float32)
    interp.set_tensor(inp['index'], x)
    interp.invoke()
    print(f"{label:6s} → {interp.get_tensor(out['index']).flatten()}")