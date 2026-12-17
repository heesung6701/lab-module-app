# 원인 분석 1 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 요청 주소 → 뷰 → 템플릿 → 모델 순서로 따라갔다.
읽은 것: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」.
추측은 「추측」이라고 적었다.

## 1. 왜 느린가

### 따라간 길

| 단계 | 위치 | 하는 일 | 쿼리 |
|---|---|---|---|
| 주소 | `catalog/urls.py:10` | `products/` → `views.product_list` (서버 창 `[디버그]` 줄의 뷰 이름과 같다) | |
| 미들웨어 · 컨텍스트 | `bakery/settings.py:23-44`, `catalog/context_processors.py:8-15` | 세션은 서명 쿠키(`SESSION_ENGINE`)라 DB를 안 쓴다. 컨텍스트 프로세서도 쿼리 없음 | 0 |
| 뷰 | `catalog/views.py:29` | `Product.objects.filter(is_active=True).order_by("category__display_order","name")` — 게으른 QuerySet, 템플릿이 처음 돌 때 1번 실행된다. `select_related`/`prefetch_related` 없음 | 1 |
| 뷰 | `catalog/views.py:30-33` | `?category=`가 있으면 `get_object_or_404(Category, slug=…)` | +1 (종류 선택 때만) |
| 뷰 | `catalog/views.py:36` · `:9-12` | `category_nav()` — 종류별 판매 중 상품 수 `annotate(Count)` | 1 |
| 템플릿 | `templates/catalog/product_list.html:5` | `{{ products\|length }}` — QuerySet을 한 번에 불러 결과 캐시에 둔다. 아래 `for`는 이 캐시를 다시 쓴다(추가 쿼리 없음) | |
| 템플릿 | `product_list.html:19` | `{{ product.category.name }}` — `category`가 불러와 있지 않아 **상품마다** 종류를 따로 조회 | **N** |
| 템플릿 | `product_list.html:23` → `catalog/models.py:51-57` | `ingredient_names` — `self.ingredients.order_by("name")` 상품마다 재료 조회 | **N** |
| 템플릿 | `product_list.html:24` → `models.py:59-63` | `stock_total` — `self.stocks.filter(store__is_open=True).aggregate(Sum)` 상품마다 재고 합계 | **N** |
| 템플릿 | `product_list.html:27` → `models.py:65-71` | `rating_summary` — 숨김 제외 평균. 템플릿이 **두 번** 부른다(`:27` 안에서 `muted` 클래스 판정 + 글자) → 상품마다 쿼리 2번 | **2N** |
| 템플릿 | `product_list.html:20, 21` | `price\|won`, `member_price` 필터는 계산만(쿼리 없음) | 0 |

### 계산한 쿼리 수와 잰 숫자

상품 1개당 5번(종류 1 + 재료 1 + 재고 1 + 별점 2), 상품 수와 무관한 쿼리는 2번(상품 목록 1 + 종류 필터 막대 1), 종류를 고르면 +1(종류 조회).

| 화면 | 상품 수 N | 계산 | 계산한 쿼리 | 잰 쿼리(`notes/problems.md` · `CONTRACT-1.md`) | 맞나 |
|---|---|---|---|---|---|
| `/products/?category=cake` | 20 | 5×20 + 2 + 1 | 103 | 103 | 맞다 |
| `/products/?category=bread` | 120 | 5×120 + 2 + 1 | 603 | 603 | 맞다 |
| `/products/` | 600 | 5×600 + 2 | 3,002 | 3,002 | 맞다 |

세 화면 모두 계산값이 잰 값과 정확히 같다. 상품 수가 6배씩 늘면 쿼리도 6배 가까이 는다 → 원인으로 본다.

### 원인 (한 문장)

목록의 행마다 템플릿이 모델의 property(`ingredient_names` · `stock_total` · `rating_summary`)와 관계(`product.category`)를 건드릴 때마다 DB를 따로 조회하는 **N+1 쿼리**다. 뷰가 한꺼번에 불러오지 않는다(`catalog/views.py:29`에 `select_related`/`prefetch_related` 없음).
같은 property 안의 `.filter()` / `.order_by()`는 prefetch로 불러 둔 결과를 쓰지 못하고 매번 새 쿼리를 만든다. 그래서 뷰에 prefetch만 추가해서는 줄지 않는다 — 이것이 아래 두 방법의 공통 조건이다.

## 2. 어떻게 고치나 — 두 방법

둘 다 제약 1(페이지 나누지 않기) · 제약 2(결과 저장 안 하기, R7)를 지킨다. 어느 쪽이든 쿼리는 5~6개로 고정된다(상품+종류 1, 재료 1, 재고 1, 리뷰 1, 종류 막대 1, 종류 선택 시 +1). 재현 테스트 G1의 「8개 이하」를 넘지 않는다.

### 방법 A — 뷰에서 한꺼번에 불러오고(prefetch), 모델 property가 불러온 값을 쓴다

- `catalog/views.py`: `select_related("category")` + `Prefetch`(재료 `order_by("name")` · 영업 매장 재고 · 숨기지 않은 리뷰, 각각 `to_attr`)
- `catalog/models.py`: 세 property가 `to_attr`로 불러온 값이 있으면 메모리에서 계산하고, 없으면 지금 쿼리로 돌아간다(상품 상세는 prefetch 없이 `rating_summary`를 쓰므로 이 대비가 꼭 필요하다).
- 템플릿은 그대로.
- 규칙(R3 · R4 · R5 반올림)을 계속 모델 한 곳이 가진다. 별점은 `ROUND_HALF_UP` 그대로 쓴다.

### 방법 B — 뷰에서 묶음 계산을 해서 목록용 값을 따로 붙인다

- `catalog/views.py`: 재료 · 재고 · 리뷰를 상품 id별로 묶어(GROUP BY 또는 한꺼번에 불러 파이썬에서 묶기) 상품마다 `ingredients_text` · `stock_sum` · `rating_text` 같은 새 속성을 붙인다.
- `templates/catalog/product_list.html`: 새 속성을 쓰도록 바꾼다.
- `models.py`는 그대로(상세 화면은 옛 property를 계속 쓴다).
- 단점: R3 · R4 · R5 계산이 모델과 뷰 **두 곳**에 생긴다. 별점 반올림(`ROUND_HALF_UP`, `rules-1.md` 용어)을 뷰에서 다시 구현하다 `round()`를 쓰면 4.25 → 4.2로 틀린다. 나중에 한쪽만 고치면 목록과 상세가 어긋난다.

### 비교

| | 방법 A (prefetch + property) | 방법 B (뷰에서 따로 계산) |
|---|---|---|
| 바꾸는 파일 | 2개: `views.py` · `models.py` | 2개: `views.py` · `product_list.html` |
| 화면 값 그대로인가 | 규칙 계산이 모델 한 곳이라 그대로 | 계산을 새로 쓰므로 값이 어긋날 위험(반올림 · 휴업 매장 · 숨김 리뷰) |
| 규칙 중복 | 없음 | 있음(R3 · R4 · R5가 두 곳) |
| 다른 화면 영향 | 상품 상세의 별점(`rating_summary`)이 함께 영향 | 없음 |
| 템플릿 변경 | 없음 | 있음(R6 링크 · `data-col` · 회원가 칸 근처를 같이 만지게 됨) |

### 추천: 방법 A

- 파일 수는 2 대 2로 같다. 그래서 파일 수만으로는 갈리지 않는다 — 두 방법 모두 파일 1개로는 고칠 수 없다(뷰가 불러오지 않으면 템플릿이 이미 불러온 값을 쓸 수 없고, 모델 property나 템플릿이 그 값을 받도록 바뀌어야 한다).
- 그래도 「화면에 보이는 값 그대로」를 지키기에는 A가 낫다. 규칙 계산을 한 곳에 두고, 템플릿(화면 글자 · `data-col` · R6 링크)을 건드리지 않는다.
- A의 대가는 상품 상세의 별점이 같은 property를 쓴다는 점이다. 그래서 아래 「영향 범위」에 상세 화면을 넣었다. prefetch가 없을 때 돌아가는 길(fallback)이 이 영향을 막는다.
- 안 고른 길: `Product` 기본 매니저에 prefetch를 넣으면 파일 1개(`models.py`)로 되지만, 장바구니 · 주문 · 예약 · 상세 등 `Product`를 읽는 모든 곳에 쿼리가 더해진다(추측: 측정하지 않았다). 범위가 너무 넓어 추천하지 않는다.
- 주의(방법 A를 쓸 때): 뷰에서 `annotate(Sum("stocks__quantity"), Sum("reviews__rating"))`처럼 한 쿼리에 합치면 재고 행 × 리뷰 행이 곱해져 합이 부풀려진다. prefetch(쿼리 분리)가 이를 피한다.

## 3. 고치면 어디까지 영향이 가나

### 수정 파일 · 건드리지 않을 파일

| 구분 | 파일 | 근거 |
|---|---|---|
| 수정 | `catalog/views.py` | 목록을 불러오는 곳(`:29-33`) |
| 수정 | `catalog/models.py` | `ingredient_names` · `stock_total` · `rating_summary`(`:51-71`)가 행마다 쿼리를 만드는 곳 |
| 건드리지 않음 | `templates/catalog/product_list.html` | 화면 글자 · `data-col` · R6 링크를 그대로 지킨다. 방법 A는 템플릿을 바꾸지 않는다 |
| 건드리지 않음 | `templates/catalog/product_detail.html` · `catalog/shop_views.py` | 상세는 자기 쿼리(`shop_views.py:24-26`)를 쓰고 `rating_summary`만 공유한다. fallback이 있으면 그대로 동작한다 |
| 건드리지 않음 | `catalog/templatetags/member.py` · `catalog/context_processors.py` · `settings.py`의 `MEMBER_DISCOUNT_RATES` | 회원가 칸은 요청 2(다른 문제) |
| 건드리지 않음 | `reservations/*` | 픽업 예약은 요청 3. `Product`를 읽지만 property를 쓰지 않는다(`reservations/views.py:21,32`) |
| 건드리지 않음 | `catalog/seeding.py` · `reservations/seeding.py` · `bakery/diagnostics.py` · `harness/` · `docs/` · 제공 테스트 도구 | `CLAUDE.md` 「폴더」 표 |

### 바꿀 코드를 쓰는 곳 (검색 결과)

| 바꿀 코드 | 쓰는 곳 |
|---|---|
| `Product.ingredient_names` | `templates/catalog/product_list.html:23` 한 곳 |
| `Product.stock_total` | `templates/catalog/product_list.html:24` 한 곳 |
| `Product.rating_summary` | `templates/catalog/product_list.html:27`(두 번) · `templates/catalog/product_detail.html:21` |
| `views.product_list` | `catalog/urls.py:10` → `/products/`, 이 주소로 가는 링크: `base.html:54` · `home.html:11,13` · `product_detail.html:5` · `order_complete.html:20` |
| `views.category_nav` | `views.py:22`(홈) · `:37`(목록) — 이번에 안 바꾼다 |

### 함께 영향받는 화면

- 상품 목록 `/products/` · 종류별 목록 `/products/?category=<slug>` (직접 고치는 화면)
- 상품 상세 `/products/<slug>/` — 「리뷰」 제목 옆 별점 요약이 같은 `rating_summary`를 쓴다(`product_detail.html:21`). 상세는 prefetch를 쓰지 않으므로 fallback 쿼리 경로로 돈다.
- 홈 · 장바구니 · 주문 완료 · 픽업 예약은 바꿀 코드(`views.product_list`, 세 property)를 쓰지 않는다 → 영향 없음.

### 영향을 받는 기능 (화면의 말로)

| 바꿀 코드 | 영향을 받는 기능 | 근거 | 지킬 기능 번호 |
|---|---|---|---|
| `catalog/views.py:product_list` | 판매 중지 상품이 목록에 안 보인다 | `views.py:29` | R1 |
| `catalog/views.py:product_list` | 종류 순서 · 같은 종류 안 상품명 가나다순 | `views.py:29` `order_by` | R2 |
| `catalog/views.py:product_list` | 종류 선택(`?category=`)으로 걸러 보기, 없는 종류는 404 | `views.py:30-33` | 새 기능 |
| `catalog/views.py:product_list` | 목록의 종류 이름 칸 | `product_list.html:19` | 새 기능 |
| `catalog/views.py:product_list` | 목록 위 「N개」 줄 수 | `product_list.html:5` | 새 기능 |
| `catalog/views.py:product_list` | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | 저장 없이 요청마다 계산(제약 2) | R7 |
| `catalog/models.py:Product.ingredient_names` | 목록의 주요 재료(3개까지, 「외 N개」) | `product_list.html:23` | R3 |
| `catalog/models.py:Product.stock_total` | 목록의 재고(영업 매장만 더함, 0이면 품절) | `product_list.html:24` | R4 |
| `catalog/models.py:Product.rating_summary` | 목록의 평균 별점과 리뷰 수, 리뷰 없음, `muted` 글자색 | `product_list.html:27` | R5 |
| `catalog/models.py:Product.rating_summary` | **상품 상세**의 리뷰 제목 옆 별점 요약 | `product_detail.html:21` | 새 기능 |
| (템플릿 · 링크, 바뀌지 않지만 같은 표) | 상품명 → 상세 화면 링크 | `product_list.html:18` | R6 |

## 4. 지킬 기능에 더해야 할 것

`notes/keep-1.md`에는 예시 한 줄(품절)만 있다. 위 표 기준으로 체크리스트에 다음이 더 필요하다.

- R1 · R2 · R3 · R4 · R5 · R6 · R7 (업무 규칙 그대로, 경계: 재료 3개/4개, 영업 0 + 휴업 있음, 4.25 → 4.3, 리뷰 없음/전부 숨김)
- **새 기능**: 상품 상세의 별점 요약(`rating_summary` 공유) — 체크리스트에 없으니 테스트로 지켜야 한다
- **새 기능**: 종류 선택(`?category=`) · 없는 종류 404 · 목록의 종류 이름 · 「N개」 줄 수
- 재고와 리뷰가 모두 있는 상품(재고 행 × 리뷰 행)의 합이 부풀지 않는다 — 방법 A를 annotate로 구현하는 실수를 잡는다

## 5. 직접 확인한 것과 추측

- 직접 읽은 것: 위 표의 모든 파일:줄. 쿼리 수 계산식과 세 측정값의 일치.
- 이번에는 `check.py`/`measure.py`를 돌리지 않았다(기존 「재현」 표의 측정값을 썼다).
- 추측: 매니저에 prefetch를 넣는 방법의 부작용 크기(측정 안 함).
