"""Paints pictures with FLUX.2 klein 4B on a 16 GB card.

The trick: the model has two big parts, one reads the words and one paints. Together they are too much for a computer with
little memory. So we load the reader first, let it read ALL the words, throw it away, and only then load the painter.
"""
import gc
import os
import time

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

import torch
import torch.nn.functional as F

MODEL = "black-forest-labs/FLUX.2-klein-4B"
VERSION = "e7b7dc27f91deacad38e78976d1f2b499d76a294"      # the exact version from the video


def help_old_cards():
    """Cards before 2018 to 2020 (like the Tesla T4) do not know the number format bf16 well. One step is done in fp16 instead."""
    if torch.cuda.is_bf16_supported(including_emulation=False):
        return
    original = F.scaled_dot_product_attention

    def attention(query, key, value, attn_mask=None, **more):
        if query.dtype != torch.bfloat16:
            return original(query, key, value, attn_mask=attn_mask, **more)
        mask = attn_mask.half() if attn_mask is not None and attn_mask.is_floating_point() else attn_mask
        return original(query.half(), key.half(), value.half(), attn_mask=mask, **more).to(query.dtype)

    F.scaled_dot_product_attention = attention


def paint(jobs, width=1280, height=720):
    """jobs: a list of dictionaries with "words", "seed" and, if you like, "look_at" (a picture or a function that gives one).
    Gives back one picture after the other, as (number, picture, seconds)."""
    if not torch.cuda.is_available():
        raise SystemExit("No NVIDIA card was found. This program needs one with about 16 GB.")
    help_old_cards()
    from diffusers import AutoencoderKLFlux2, Flux2KleinPipeline, Flux2Transformer2DModel
    from transformers import AutoTokenizer, Qwen3ForCausalLM
    half = torch.bfloat16

    # Every picture starts as noise, and the seed says which noise. Torch 2.8 makes other noise than newer versions when it is asked
    # for small numbers. So we ask for exact numbers and make them small afterwards. Then a seed gives the same picture everywhere.
    from diffusers.pipelines.flux2 import pipeline_flux2_klein as klein
    if not hasattr(klein, "their_noise"):
        klein.their_noise = klein.randn_tensor
        klein.randn_tensor = lambda shape, generator=None, device=None, dtype=None, **more: klein.their_noise(
            shape, generator=generator, device=device, dtype=torch.float32, **more).to(dtype)

    print("Reading all the words ...", flush=True)
    reader = Qwen3ForCausalLM.from_pretrained(MODEL, revision=VERSION, subfolder="text_encoder", dtype=half, device_map="cuda")
    words = AutoTokenizer.from_pretrained(MODEL, revision=VERSION, subfolder="tokenizer")
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, revision=VERSION, transformer=None, vae=None, text_encoder=reader, tokenizer=words)
    with torch.no_grad():
        read = [pipe.encode_prompt(prompt=j["words"], device="cuda")[0].cpu() for j in jobs]
    pipe = reader = None
    gc.collect()
    torch.cuda.empty_cache()

    print("Loading the painter ...", flush=True)
    painter = Flux2Transformer2DModel.from_pretrained(MODEL, revision=VERSION, subfolder="transformer", torch_dtype=half, device_map="cuda")
    vae = AutoencoderKLFlux2.from_pretrained(MODEL, revision=VERSION, subfolder="vae", torch_dtype=half).to("cuda")
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, revision=VERSION, text_encoder=None, tokenizer=None, transformer=painter, vae=vae)
    pipe.vae.enable_tiling()
    pipe.set_progress_bar_config(disable=True)

    for n, job in enumerate(jobs):
        start = time.time()
        other = job.get("look_at")
        other = other() if callable(other) else other
        picture = pipe(prompt_embeds=read[n].to("cuda"), image=other, height=height, width=width, num_inference_steps=4,
                       guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(job["seed"])).images[0]
        yield n, picture, time.time() - start
