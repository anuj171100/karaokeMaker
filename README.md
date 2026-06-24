Engine that takes lyrics and song mp3/mp4 as input


Output: Karaoke mp4 file, with animatied lyrics as visuals and music as audio.


Layered architecture

Modules:
1. Audio Maker Module: 
    -Extract music from song audio.
    -Extract vocals from song audio.
2. Visual Maker Module:
    - Parse Lyrics Module
    - Lyrics Vocals Alignment Module(segment lyrics with start and end time)
    - JSON Lyrics to visual Module
    - Animation maker(highlight shifter, linear with sentence char size/ time)(Layer 2)
