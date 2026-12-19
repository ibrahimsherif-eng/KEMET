import math

from heritage_ai.nlp.pipeline import LocalNLP, clean_text, normalize, prepare_response, tokenize


def test_study_actions_preserve_punctuation_boundaries():
    from heritage_ai.nlp.action_planner import plan

    assert plan("rotate!") == [{"type": "rotate", "degrees": 90}]
    assert plan("إِعادة؟") == [{"type": "return_to_idle"}]


def test_bilingual_cleaning_preserves_meaning():
    assert clean_text(' <b>NOT</b> gold\x00  ') == 'NOT gold'
    assert normalize('إِلَى الـقناع') == 'الي القناع'
    assert tokenize('Mask 1323 قناع') == ['mask', '1323', 'قناع']


def test_vectorization_and_negation():
    nlp = LocalNLP(['gold mask', 'gold statue', 'قناع ذهب'])
    result = nlp.incoming('The mask is NOT gold')
    assert 'not' in result.features and 'the' not in result.features
    assert result.text == 'The mask is NOT gold'
    assert math.isclose(sum(v * v for v in result.vector.values()), 1)
    assert result.vector['mask'] > result.vector['gold']
    assert nlp.incoming('قناع').vector == {'قناع': 1.0}
    assert nlp.incoming('xyz').vector == {}
    assert LocalNLP([]).incoming('anything').vector == {}


def test_outgoing_cleaning():
    assert prepare_response('**Gold** [mask](https://example.org)\n') == 'Gold mask'
    assert prepare_response('قِنَاع توت عنخ آمون') == 'قِنَاع توت عنخ آمون'
