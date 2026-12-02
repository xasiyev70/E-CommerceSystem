import uuid
from datetime import datetime


def unikalId(): 
    unikalId = str(uuid.uuid3()) 
 
def createdAt():
    createDate = datetime.now()