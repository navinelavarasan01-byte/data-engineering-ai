import logging
import torch

from transformers import AutoTokenizer, AutoModelForCausalLM

logger = logging.getLogger(__name__)

MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"


class LLMEngine:

    def __init__(self):
        self.tokenizer = None
        self.model = None
        self.last_response_truncated = False

    def load_model(self):

        if self.model is not None:
            return

        logger.info("Loading Qwen AI model...")

        self.tokenizer = AutoTokenizer.from_pretrained(
            MODEL_NAME,
            local_files_only=True
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            MODEL_NAME,
            local_files_only=True,
            torch_dtype=torch.float32
        )

        self.model.eval()

        logger.info("Qwen AI model loaded successfully.")

    def generate_response(
        self,
        prompt,
        max_new_tokens=300
    ):

        if self.model is None:
            self.load_model()

        self.last_response_truncated = False

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a careful AI Data Analyst. "
                    "Use only the supplied evidence. "
                    "Never invent facts, numbers, or business context. "
                    "Keep responses concise and complete."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]

        formatted_prompt = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True
        )

        inputs = self.tokenizer(
            formatted_prompt,
            return_tensors="pt"
        )

        with torch.no_grad():

            outputs = self.model.generate(
    **inputs,
    max_new_tokens=max_new_tokens,
    do_sample=False,
    temperature=1.0,
    top_p=1.0,
    top_k=50,
    pad_token_id=self.tokenizer.eos_token_id,
    eos_token_id=self.tokenizer.eos_token_id
)

        generated_tokens = outputs[0][
            inputs["input_ids"].shape[1]:
        ]

        response = self.tokenizer.decode(
            generated_tokens,
            skip_special_tokens=True
        ).strip()

        self.last_response_truncated = (
            len(generated_tokens) >= max_new_tokens
            and (
                len(generated_tokens) == 0
                or generated_tokens[-1].item()
                != self.tokenizer.eos_token_id
            )
        )

        if self.last_response_truncated:
            logger.warning(
                "AI response may have reached the token limit."
            )

        if not response:
            logger.warning("AI model returned an empty response.")

        return response
