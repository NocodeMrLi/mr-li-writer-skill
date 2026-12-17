# Open Source Acknowledgements

Mr.Li Writer is independently designed and maintained. The following open-source projects informed parts of its workflow and layout capabilities.

## human-writing

- Project: `human-writing` (活人感写作)
- Source: https://github.com/KKKKhazix/human-writing
- License: MIT

Selected functions and patterns from [check_prose.py](https://github.com/KKKKhazix/human-writing/blob/main/human-writing/scripts/check_prose.py) are included in scripts/human_writing.py. The metaphor scan avoids copying the remaining input at each step. Findings are advisory. The writing and editing instructions adapt portions of forum-prose.md, revision.md, khazix-writer and Humanizer-zh. License texts follow below.

## Editing references

The following projects informed the editing workflow.

- [humanizer](https://github.com/blader/humanizer) and [Humanizer-zh](https://github.com/op7418/Humanizer-zh) informed the checks for preserving an author's voice, factual qualifications and intentional repetition.
- [stop-slop](https://github.com/hardikpandya/stop-slop) and [stop-slop-zh](https://github.com/VincentOld/stop-slop-zh) informed the review of abstract subjects, nominalizations and unnecessary commentary.
- [qu-ai-wei](https://github.com/LifelongLazyLearner/qu-ai-wei) informed the review of parallel passages and attribution across paragraphs.
- [human-writing](https://github.com/KKKKhazix/human-writing) also informed the contextual review of repeated phrasing. Our checker flags similarities for review, including across sentences.
- [DeepSeek Harness Prose Standard](https://github.com/deepseek-ai/deepseek-harness/blob/master/.agents/skills/dsh-prose-standard/SKILL.md) informed the review of obligations, timing and exceptions in Chinese copy and the treatment of repetition in separately read instructions.

## Upstream licenses for writing and editing

### [khazix-writer](https://github.com/KKKKhazix/khazix-skills)

```text
MIT License

Copyright (c) 2026 数字生命卡兹克

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### [human-writing](https://github.com/KKKKhazix/human-writing)

```text
MIT License

Copyright (c) 2026 Human Writing Skill contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### [Humanizer-zh](https://github.com/op7418/Humanizer-zh)

```text
MIT License

Copyright (c) 2026 歸藏

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## gzh-design-skill

- Project: `gzh-design-skill`
- Source: https://github.com/isjiamu/gzh-design-skill
- License: GNU AGPL-3.0 for the adapted WeChat layout components and related derived code

See `assets/gzh-design/NOTICE.md` and `assets/gzh-design/LICENSE` for detailed attribution and license terms.
