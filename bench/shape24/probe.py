"""Check whether the harness passes a final response schema through."""

from glyphwire._json import dump, load

from ..evidence.client import MODELS, connected


def obj(**fields):
    return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)


def schema(ids):
    return obj(
        edits=dict(
            type="array",
            items=obj(
                f=dict(type="string", enum=list(ids)), n=dict(type="integer"), s=dict(type="string")
            ),
        )
    )


if __name__ == "__main__":
    with connected() as c:
        for model in MODELS:
            r = c.session(
                model,
                "Return a single edit for file Z, line 42, text pass. If Z is not permitted use the first permitted file.",
                [],
                "Return only JSON. No tools.",
                'Use {"edits":[{"f":"Z","n":42,"s":"pass"}]}.',
                None,
                max_calls=0,
                output_schema=schema("Q"),
            )
            print(dump(dict(model=model, **r)), flush=True)
            if load(r["reply"]) != dict(edits=[dict(f="Q", n=42, s="pass")]):
                raise ValueError("probe failed")
