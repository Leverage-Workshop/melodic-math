from fl_docs.embed import query_prefix


def test_models_trained_with_a_query_instruction_get_it():
    assert query_prefix("BAAI/bge-base-en-v1.5").startswith("Represent this sentence")
    assert query_prefix("snowflake/snowflake-arctic-embed-m").startswith("Represent this sentence")
    assert query_prefix("thenlper/gte-base") == ""
