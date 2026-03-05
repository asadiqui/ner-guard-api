import os
import shutil
from optimum.onnxruntime import ORTModelForTokenClassification, ORTQuantizer
from optimum.onnxruntime.configuration import AutoQuantizationConfig
from transformers import AutoTokenizer
from dotenv import load_dotenv

def build_model():
    # Load configuration
    load_dotenv()
    base_model_name = os.getenv("BASE_MODEL_NAME", "Davlan/distilbert-base-multilingual-cased-ner-hrl")
    save_dir = os.getenv("MODEL_DIR", "onnx_model")
    use_token = os.getenv("USE_HF_TOKEN", "false").lower() == "true"
    token = os.getenv("HF_TOKEN", None) if use_token else None

    temp_dir = "temp_onnx_fp32"
    
    # Clean up any leftover temp directory from a previous failed run
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)

    print(f"Loading '{base_model_name}' (Token auth: {use_token})")
    print(f"Exporting to temporary directory '{temp_dir}'...")
    
    # Export to ONNX
    tokenizer = AutoTokenizer.from_pretrained(base_model_name, token=token)
    model = ORTModelForTokenClassification.from_pretrained(base_model_name, export=True, token=token)
    
    os.makedirs(temp_dir, exist_ok=True)
    tokenizer.save_pretrained(temp_dir)
    model.save_pretrained(temp_dir)

    # Quantize to INT8
    print(f"Quantizing model to '{save_dir}' (INT8)...")
    quantizer = ORTQuantizer.from_pretrained(temp_dir)
    dqconfig = AutoQuantizationConfig.avx2(is_static=False, per_channel=True)
    quantizer.quantize(save_dir=save_dir, quantization_config=dqconfig)
    
    print("Copying tokenizer to final destination...")
    # Load tokenizer directly from the base model instead of the temp directory 
    # to avoid the fix_mistral_regex side-effect causing item assignment errors later on
    tokenizer = AutoTokenizer.from_pretrained(base_model_name, token=token)
    tokenizer.save_pretrained(save_dir)

    print("Cleaning up temporary FP32 files...")
    shutil.rmtree(temp_dir)

    # Auto-update .gitignore to ensure the dynamic directory isn't tracked
    if os.path.exists(".gitignore"):
        with open(".gitignore", "r+") as f:
            content = f.read()
            # Basic check to avoid duplication
            if f"{save_dir}/" not in content and save_dir not in content:
                f.write(f"\n# Auto-added dynamic MODEL_DIR\n{save_dir}/\n")

    print(f"\n✅ Build complete! Optimized ONNX engine is fully contained in '{save_dir}'.")

if __name__ == "__main__":
    build_model()
