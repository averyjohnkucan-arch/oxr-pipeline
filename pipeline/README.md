# OXR local document pipeline

[Powered by SoMark OXR](https://github.com/SoMarkAI/OXR)

This public fork runs the original OXR 1.0 document API, D-FINE layout detector and vLLM recognizer on your own NVIDIA GPU. It adds a verified model installer and a file-to-Markdown client. It preserves source revision `b2ee4ac12ed220bf7fefa74951babf0d3b05e766` and model revision `c708407f9d2b4df658f2543d9132b62bb7221df4`. The 23-file manifest covers the recognition weights, layout weights, tokenizer, native vLLM plugin and model-card files. The weights download directly from SoMark. [Source](https://github.com/SoMarkAI/OXR/tree/b2ee4ac12ed220bf7fefa74951babf0d3b05e766) · [Model](https://huggingface.co/SoMarkAI/OXR-1.0/tree/c708407f9d2b4df658f2543d9132b62bb7221df4) · [Checksums](model.json)

## Install and run

Use Python 3.11 or newer, Linux x86-64, an NVIDIA driver compatible with CUDA 13, and Docker configured for NVIDIA devices. The benchmark machine had a 24 GB Blackwell laptop GPU. The upstream README includes a native three-environment deployment for installations without Docker.

```sh
git clone --branch v0.1.0 https://github.com/averyjohnkucan-arch/oxr-pipeline.git
cd oxr-pipeline
python3 pipeline/fetch_model.py models/OXR-1.0
docker build -f docker/Dockerfile.allinone -t local-oxr:0.1.0 .
docker run --rm --gpus all --ipc=host -p 127.0.0.1:8000:8000 \
  -v "$PWD/models/OXR-1.0:/models/OXR-1.0:ro" -e MODEL_PATH=/models/OXR-1.0 local-oxr:0.1.0
```

In a second shell, install the small client and convert a file. The local API accepts PDFs and images. It returns Markdown in one synchronous request.

```sh
python3 -m venv .client
.client/bin/pip install httpx
.client/bin/python pipeline/to_markdown.py invoice.pdf -o invoice.md
```

To reuse an existing OXR snapshot, run `python3 pipeline/fetch_model.py models/OXR-1.0 --link-from /path/to/canonical/OXR-1.0`. The installer checks SHA-256 and the registered locally computed MD5 before linking, and reuses matching existing files. `--verify` checks the installed directory offline. For Docker, mount a self-contained model directory, or mount the canonical directory directly when the model files are absolute symlinks. The upstream API accepts repeated `output_formats` fields for other formats. [Upstream deployment and API](../README.md)

## Terms and handoff

SoMark's code license supplements Apache 2.0 and requires prominent linked attribution when providing products or services under its terms. Its stated commercial thresholds are USD 2 million in total funding or annual revenue, calculated with affiliates. Personal use and non-commercial research have a stated exemption. Review the separate model terms for use and redistribution of the weights. The fork carries the source notice, third-party notices, weight license and Apache 2.0 text. [Code terms](../LICENSE) · [Model terms](licenses/OXR-model.txt) · [NOTICE](../NOTICE) · [Apache 2.0](licenses/Apache-2.0.txt)

The frozen 100-page benchmark roster is included in the source. Use the same hardware, warmup, concurrency and evaluation denominator when comparing this pipeline to another recognizer. The original upstream 100-page speed table was measured on a different GPU. [Benchmark protocol](../docs/benchmark.md) · [100-page roster](../docs/frozen-100-pages.json)

The native GPU test on December 3, 2026 (Pacific time) installed the fork from GitHub, started the three upstream services with the linked weights in offline mode, and converted an image-only PDF through the document API. The Markdown preserved the receipt title, number, quantity and total. [Verification](verification.json)
