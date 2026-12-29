from . import eyes, projection, sculpt


def build(board):
    head = sculpt.build()
    projection.bake(head, board)
    sculpt.refine(head)
    eyes.build()
