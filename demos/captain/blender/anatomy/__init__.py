from . import body, brows, eyes, mouth, performance, projection, sculpt


def build(board, transform=None):
    head = sculpt.build(transform)
    eyes.sculpt_lids(head)
    projection.bake(head, board)
    if transform is not None:
        body.finish(head, transform)
    performance.expressions(head)
    brows.build(head)
    eyes.build()
    mouth.build()
