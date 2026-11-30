from enum import Enum
import json 

class InputType(Enum):
    key_press = 1
    click = 2
    scroll = 3

class Input:
    def __init__(self,type:InputType,data):
        self.type = type.name
        self.data = data

    def to_dict(self):
        return {
            "type" : self.type,
            "data" : self.data
        }

    def to_json(self):
        return json.dumps(self.to_dict())


if __name__ == '__main__':
    test_input = Input(InputType.click,(0,0)) 
    print(test_input.to_json())