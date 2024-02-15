class ActuatorStatus: 
    def __init__(self, *args, **kwargs):
        self.ards = args
        self.kwargs = kwargs 
    
    def actuator_outputs_ok(self):
        pass