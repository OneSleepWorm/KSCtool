with open('./data/test2.bin', 'wb+') as f:
    f.write(bytes(range(256))*4)