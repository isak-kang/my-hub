# 외부 코드와 라이선스

이 폴더에 들어 있거나, 빌드 결과(`dist/`)에 포함되는 외부 코드·글꼴·문서의 라이선스를 정리해요.
라이선스를 지키는 방법을 바꿀 때는 이 파일도 함께 고쳐요.

## 배포되는 것 (빌드 결과 `dist/`)

`package.json`의 `dependencies`에 있는 패키지가 사용자에게 배포돼요. 빌드 도구(`devDependencies`)는 배포되지 않지만, 결과물에 CSS나 복사한 코드가 들어가는 `tailwindcss`, `tw-animate-css`, `shadcn`은 배포되는 것으로 취급해요(`scripts/licenses.mjs`의 `SHIPPED_DEV`).

- `pnpm build`는 마지막에 `dist/THIRD_PARTY_LICENSES.txt`를 만들어요. 배포되는 모든 패키지의 이름, 버전, 라이선스 전문이 들어 있어요. **배포할 때 이 파일을 함께 올려요.**
- 패키지에 라이선스 파일이 없으면 빌드가 실패해요. 원본 저장소의 라이선스를 `licenses/<패키지 이름>.txt`로 저장하면 돼요.
  - `licenses/overlay-kit.txt`: overlay-kit(MIT, Viva Republica)은 npm 패키지에 라이선스 파일이 빠져 있어서 원본 저장소에서 가져왔어요.
- `pnpm check`의 `license-check`가 라이선스를 검사해요.
  - 배포되는 것: MIT, ISC, Apache-2.0, BSD, 0BSD, Unlicense, CC0-1.0, BlueOak-1.0.0, OFL-1.1만 허용해요.
  - `devDependencies`: GPL, AGPL, SSPL, 비상업(CC-BY-NC) 같은 라이선스와 라이선스 없음은 허용하지 않아요.
  - 새 라이선스를 허용 목록에 넣기 전에 사용자에게 먼저 물어봐요.

### 글꼴

- **Pretendard** (SIL Open Font License 1.1, Kil Hyung-jin): 패키지에 든 파일을 그대로 써요. OFL은 글꼴 파일과 함께 라이선스를 배포해야 하고, 글꼴을 고치면 "Pretendard"라는 이름을 쓸 수 없어요. 라이선스는 `THIRD_PARTY_LICENSES.txt`에 들어가요. 글꼴 파일을 직접 고치거나 따로 판매하지 않아요.

## 저장소에만 있는 것 (배포되지 않음)

### 커밋하는 Claude Code 스킬

| 위치 | 출처 | 라이선스 |
|---|---|---|
| `.claude/skills/impeccable/`, `.claude/agents/impeccable-*.md` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) v4.13.22 | Apache-2.0. `LICENSE`, `NOTICE.md`를 함께 둬요 |
| `.claude/skills/impeccable/reference/ios.md`, `android.md` | [ehmo/platform-design-skills](https://github.com/ehmo/platform-design-skills)를 Impeccable이 다시 쓴 것 | MIT. `LICENSE-platform-design-skills` |
| `.claude/skills/impeccable/scripts/modern-screenshot.umd.js` | [qq15725/modern-screenshot](https://github.com/qq15725/modern-screenshot) (Impeccable이 함께 배포) | MIT. `LICENSE-modern-screenshot` |

Apache-2.0은 파일을 고치면 고쳤다는 사실을 파일에 적어야 해요. 고치지 않고 그대로 써요.

### 커밋하지 않는 스킬 (`pnpm skills:install`로 설치)

`skills-lock.json`에 고정된 버전을 각자 원본 저장소에서 받아요. `.gitignore`에 들어 있어요.

| 스킬 | 출처 | 커밋하지 않는 이유 |
|---|---|---|
| `shadcn` | [shadcn-ui/ui](https://github.com/shadcn-ui/ui) (MIT) | 설치 도구가 폴더를 통째로 다시 써서, 함께 둔 라이선스 파일이 지워져요. 원본에서 받는 편이 확실해요 |
| `toss-tech-design-v2` | [Ilbie/Toss-Design-Skill](https://github.com/Ilbie/Toss-Design-Skill) (MIT, 비공식) | MIT는 스킬 작성자가 쓴 글에만 적용되고, 정리 대상인 toss.tech 글의 권리는 비바리퍼블리카에 있다고 스킬이 직접 밝혀요. 공개 저장소에서 다시 배포하지 않아요 |

## 토스 관련

- 이 프로젝트는 토스(비바리퍼블리카)와 관계없어요. 토스가 공개한 디자인 글의 원칙을 참고할 뿐이에요.
- 결과물에 넣지 않는 것: 토스 이름과 로고, Toss Product Sans, 토스페이스, TDS 컴포넌트와 피그마 UI Kit([라이선스](https://developers-apps-in-toss.toss.im/design/prepare/figma-ui-license.html)상 앱인토스 앱 전용), 토스 화면을 그대로 베낀 화면.
- 토스가 MIT로 공개한 라이브러리(`overlay-kit`, `es-toolkit`)는 다른 라이브러리와 똑같이 라이선스를 지키며 써요.

## 기타

- 아이콘(`public/favicon.svg`)은 이 프로젝트에서 직접 그렸어요.
- shadcn 컴포넌트(`src/components/ui/`)는 shadcn/ui(MIT)에서 복사해 고친 코드예요. `shadcn` 패키지(MIT)의 CSS도 빌드에 들어가요.
