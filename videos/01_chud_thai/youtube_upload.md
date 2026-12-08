# Video 01 — ชุดไทยขึ้นทะเบียนยูเนสโก

**File:** `video01_chud_thai_unesco.mp4` (1080×1920, 88 sec, YouTube Shorts)
**Voice:** ElevenLabs "Duang – Deep, Engaging Storyteller" (voice_id `jucSqawHKM1rUNf78oZQ`), model `eleven_v4`, stability 0.6, similarity 0.8, style 0.15, speed 0.95
**Visuals:** Original text graphics only. No TV clips or third-party footage, so no copyright risk.

## Title (pick one)
- ชุดไทยขึ้นทะเบียนยูเนสโกแล้ว! รู้ไหม จุดเริ่มต้นมาจากไหน
- ชุดไทยเป็นมรดกโลกทางวัฒนธรรมแล้ว | ที่มาของชุดไทยพระราชนิยม 8 แบบ

## Description
ข่าวดีของคนไทยทั้งประเทศ 🇹🇭 วันที่ 2 ธันวาคม 2569 ยูเนสโกประกาศขึ้นทะเบียน "ชุดไทย" เป็นมรดกวัฒนธรรมที่จับต้องไม่ได้ของมนุษยชาติ ในการประชุมคณะกรรมการระหว่างรัฐบาลฯ ครั้งที่ 21 ณ เมืองเซี่ยเหมิน ประเทศจีน นับเป็นรายการที่ 7 ของไทย

ย้อนไปเมื่อ พ.ศ. 2503 สมเด็จพระพันปีหลวงทรงเตรียมตามเสด็จในหลวงรัชกาลที่ 9 เยือนสหรัฐอเมริกาและยุโรป จึงเกิดเป็น "ชุดไทยพระราชนิยม" 8 แบบ ที่คนไทยสวมใส่มาจนถึงวันนี้

💬 คุณมีชุดไทยตัวโปรดไหม? เล่าให้ฟังในคอมเมนต์
🔔 กดติดตาม เรื่องจริงบ้านเรา

แหล่งข้อมูล:
- ยูเนสโก: ich.unesco.org
- กระทรวงวัฒนธรรม / กรมส่งเสริมวัฒนธรรม
- ไทยรัฐ, ฐานเศรษฐกิจ, Time Out Bangkok (ธ.ค. 2569)

#ชุดไทย #ยูเนสโก #มรดกวัฒนธรรม #ชุดไทยพระราชนิยม #เรื่องจริงบ้านเรา #Shorts

## Before you publish (please check)
1. **Royal language (ราชาศัพท์):** Have someone who knows the royal register check how the narration refers to the Queen Mother, especially "ทรงเตรียมตามเสด็จ" and "ทรงให้ค้นคว้า". It is especially important to get this right during the mourning period.
2. **UNESCO page:** Look up the official entry at ich.unesco.org and confirm the exact element name. Everything I found so far comes from Thai news reports.
3. **"7th element":** The count (Khon, Nuad Thai, Nora, Songkran, Tom Yum Kung, Kebaya, Chud Thai) comes from ฐานเศรษฐกิจ. Kebaya was a joint nomination with other countries, so if you want to be extra careful, change the line to "รายการที่ 7 ที่ไทยมีส่วนร่วม".

## Rebuilding after a script change
Edit `scenes.py`, delete the affected `audio/sNN.*` files, then run:
`python3 tts.py && python3 build.py && node render.js` and run the ffmpeg line from the build log.
