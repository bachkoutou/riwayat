"""Run with the training env: .venv-train/bin/python -I tests/test_rebuild_float.py"""
import os
import sys
import unittest

import numpy as np
from onnx import helper, numpy_helper

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "train"))
from rebuild_float import chunk_scale, derived, int8_weights  # noqa: E402


def graph(**arrays):
    return helper.make_model(helper.make_graph([], "g", [], [], [numpy_helper.from_array(a, n) for n, a in arrays.items()]))


class Rebuild(unittest.TestCase):
    def test_dequantizes_matrices_and_keeps_weights_whose_own_name_ends_in_scale(self):
        w = int8_weights(graph(**{"onnx::MatMul_1_quantized": np.array([[2, -4]], np.int8),
                                  "onnx::MatMul_1_scale": np.array(0.5, np.float32),
                                  "onnx::MatMul_1_zero_point": np.array(0, np.int8),
                                  "layers.0.bypass.bypass_scale": np.array([0.7], np.float32)}))
        self.assertEqual(sorted(w), ["layers.0.bypass.bypass_scale", "onnx::MatMul_1"])
        np.testing.assert_allclose(w["onnx::MatMul_1"], [[1.0, -2.0]])

    def test_a_downsample_bias_comes_back_from_its_softmax(self):
        ours = {"encoder.encoders.1.downsample.bias": np.array([0.1, -0.3], np.float32)}
        e = np.exp(ours["encoder.encoders.1.downsample.bias"])
        their = np.array([0.8, 0.2], np.float32)
        k, bias = derived(ours, (e / e.sum()).astype(np.float32), their)
        self.assertEqual(k, "encoder.encoders.1.downsample.bias")
        np.testing.assert_allclose(np.exp(bias) / np.exp(bias).sum(), their, rtol=1e-6)

    def test_conv_edges_give_back_the_phones_chunk_scale_at_its_chunk_size(self):
        rng = np.random.default_rng(0)
        ours = {"conv_module1.depthwise_conv.chunkwise_conv_scale": rng.normal(size=(2, 3, 5)).astype(np.float32)}
        their = rng.normal(size=(3, 4)).astype(np.float32)
        k, edges = derived(ours, chunk_scale(ours["conv_module1.depthwise_conv.chunkwise_conv_scale"], 4), their)
        self.assertEqual(k, "conv_module1.depthwise_conv.chunkwise_conv_scale")
        np.testing.assert_allclose(chunk_scale(edges, 4), their, rtol=1e-6)


if __name__ == "__main__":
    unittest.main()
