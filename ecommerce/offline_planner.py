"""Deliberately constrained command planner, not an LLM or a natural-language model."""

import re

from .service import APIError
from .shopping_tools import ToolCall


HELP = ('Try “show products”, “add 2 coffee and 1 mug”, “set coffee to 3”, '
        '“remove mug”, “apply coupon CODE”, “remove coupon”, “show cart”, or “checkout”. '
        'Use one command per message. Checkout opens a demo payment page for your confirmation.')
WORDS = dict(zip(("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"), range(1, 11)))
ALIASES = {
    "coffee": ("coffee", "coffee bean", "coffee beans"),
    "tea": ("tea", "green tea"),
    "mug": ("mug", "mugs", "ceramic mug", "ceramic mugs"),
    "filter": ("filter", "filters", "coffee filter", "coffee filters"),
    "kettle": ("kettle", "kettles", "limited edition kettle"),
}


def product_id(text):
    normalized = " ".join(text.lower().split())
    for key, aliases in ALIASES.items():
        if normalized in aliases:
            return key
    raise APIError(400, "PRODUCT_NOT_UNDERSTOOD", f'I could not identify “{text}”. Try “show products” for product names.')


class OfflinePlanner:
    mode = "offline-demo"

    def plan(self, message, context=None):
        text = message.strip().rstrip(".!?").strip()
        text = re.sub(r"^please\s+", "", text, flags=re.I)
        lower = text.lower()
        if lower in {"products", "show products", "list products", "browse products", "what can i buy"}:
            return [ToolCall("list_products", {})]
        if lower in {"cart", "my cart", "show cart", "show my cart", "view cart"}:
            return [ToolCall("view_cart", {})]
        if lower in {"checkout", "check out", "go to checkout", "proceed to checkout"}:
            return [ToolCall("prepare_checkout", {})]
        if lower in {"remove coupon", "clear coupon"}:
            return [ToolCall("remove_coupon", {})]
        coupon = re.fullmatch(r"(?:apply|use)(?:\s+(?:coupon|code))?\s+([^\s]+)", text, re.I)
        if coupon:
            return [ToolCall("apply_coupon", {"coupon_code": coupon[1]})]
        add = re.fullmatch(r"add\s+(.+?)(?:\s+to (?:my|the) cart)?", text, re.I)
        if add:
            parts = re.split(r"\s+and\s+|\s*,\s*", add[1], flags=re.I)
            if len(parts) > 8:
                raise APIError(400, "TOO_MANY_ACTIONS", "Add at most eight product lines per message")
            calls = []
            for part in parts:
                item = re.fullmatch(r"(?:(-?\d+|one|two|three|four|five|six|seven|eight|nine|ten|a|an)\s+)?(.+)", part, re.I)
                if not item:
                    raise APIError(400, "COMMAND_NOT_UNDERSTOOD", HELP)
                amount = item[1].lower() if item[1] else "1"
                quantity = WORDS.get(amount, 1 if amount in {"a", "an"} else None)
                if quantity is None:
                    quantity = int(amount)
                calls.append(ToolCall("add_to_cart", {"product_id": product_id(item[2]), "quantity": quantity}))
            return calls
        update = re.fullmatch(r"set\s+(.+?)\s+to\s+(-?\d+)", text, re.I)
        if update:
            return [ToolCall("set_cart_quantity", {"product_id": product_id(update[1]), "quantity": int(update[2])})]
        remove = re.fullmatch(r"remove\s+(.+?)(?:\s+from (?:my|the) cart)?", text, re.I)
        if remove:
            return [ToolCall("remove_from_cart", {"product_id": product_id(remove[1])})]
        # Unknown/ambiguous text never falls through to a mutation.
        return []
