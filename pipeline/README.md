# OXR local document pipeline

[Powered by SoMark OXR](https://github.com/SoMarkAI/OXR)

This public fork runs the original OXR 1.0 document API, D-FINE layout detector and vLLM recognizer on your own NVIDIA GPU. It adds a verified model installer and a file-to-Markdown client. It preserves source revision `b2ee4ac12ed220bf7fefa74951babf0d3b05e766` and model revision `c708407f9d2b4df658f2543d9132b62bb7221df4`. The 23-file manifest covers the recognition weights, layout weights, tokenizer, native vLLM plugin and model-card files. The weights download directly from SoMark. [Source](https://github.com/SoMarkAI/OXR/tree/b2ee4ac12ed220bf7fefa74951babf0d3b05e766) · [Model](https://huggingface.co/SoMarkAI/OXR-1.0/tree/c708407f9d2b4df658f2543d9132b62bb7221df4) · [Checksums](model.json)

## Install and run

Use Python 3.11 or newer, Linux x86-64, an NVIDIA driver compatible with CUDA 13, and Docker configured for NVIDIA devices. The benchmark machine had a 24 GB Blackwell laptop GPU. The upstream README includes a native three-environment deployment. The native recognizer listens on 127.0.0.1 by default. An operator can select another bind address with OXR_RECOGNIZER_HOST.

```sh
git clone --branch v0.1.2 https://github.com/averyjohnkucan-arch/oxr-pipeline.git
cd oxr-pipeline
python3 pipeline/fetch_model.py models/OXR-1.0
docker build -f docker/Dockerfile.allinone -t local-oxr:0.1.2 .
docker run --rm --gpus all --ipc=host -p 127.0.0.1:8000:8000 \
  -v "$PWD/models/OXR-1.0:/models/OXR-1.0:ro" -e MODEL_PATH=/models/OXR-1.0 local-oxr:0.1.2
```

In a second shell, install the small client and convert a file. The file export stores linked PNG figures in a neighboring assets folder. Move that folder with the Markdown. Use `--image-format base64` for one self-contained Markdown file or `--image-format none` to omit figures. The local API accepts PDFs and images. It returns Markdown in one synchronous request.

```sh
python3 -m venv .client
.client/bin/pip install httpx 'markdown-it-py>=3'
.client/bin/python pipeline/to_markdown.py invoice.pdf -o invoice.md
```

To reuse an existing OXR snapshot, run `python3 pipeline/fetch_model.py models/OXR-1.0 --link-from /path/to/canonical/OXR-1.0`. The installer checks SHA-256 and the registered locally computed MD5 before linking, and reuses matching existing files. `--verify` checks the installed directory offline. For Docker, mount a self-contained model directory, or mount the canonical directory directly when the model files are absolute symlinks. The upstream API accepts repeated `output_formats` fields for other formats. [Upstream deployment and API](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/v0.1.2/README.md)

The file client preserves image examples inside Markdown code blocks. In the web demo, **Download Markdown** embeds the document’s figure and table images in the saved file. You can open it offline after the demo job expires.

The API accepts the image modes `url`, `base64` and `none` in `element_formats`. URL mode serves content-addressed PNGs under `/v1/images/`. The file client copies them before committing the Markdown, so the export opens offline. The server stores API figures in `api-images/` beneath the configured image output directory. The base64 and none modes do not write those figures to disk.

## Terms and handoff

SoMark's code license supplements Apache 2.0 and requires prominent linked attribution when providing products or services under its terms. Its stated commercial thresholds are USD 2 million in total funding or annual revenue, calculated with affiliates. Personal use and non-commercial research have a stated exemption. Review the separate model terms for use and redistribution of the weights. The fork carries the source notice, third-party notices, weight license and Apache 2.0 text. [Code terms](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/v0.1.2/LICENSE) · [Model terms](licenses/OXR-model.txt) · [NOTICE](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/v0.1.2/NOTICE) · [Apache 2.0](licenses/Apache-2.0.txt)

The frozen 100-page benchmark roster is included in the source. Use the same hardware, warmup, concurrency and evaluation denominator when comparing this pipeline to another recognizer. The original upstream 100-page speed table was measured on a different GPU. [Benchmark protocol](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/v0.1.2/docs/benchmark.md) · [100-page roster](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/v0.1.2/docs/frozen-100-pages.json)

The native GPU test on December 3, 2026 (Pacific time) installed the fork from GitHub, started the three upstream services with the linked weights in offline mode, and converted an image-only PDF through the document API. The Markdown preserved the receipt title, number, quantity and total. [Verification](verification.json)

On December 5, 2026, the published v0.1.1 wheel and tools converted an image-only receipt to Markdown on an RTX PRO 5000 Blackwell Laptop GPU. The figure export preserved the original crop after moving the Markdown and its assets to another directory. The report includes the installer checks, six repairs and results from 664 automated tests. [v0.1.1 acceptance results](https://github.com/averyjohnkucan-arch/oxr-pipeline/blob/main/pipeline/validation/v0.1.1.json)
