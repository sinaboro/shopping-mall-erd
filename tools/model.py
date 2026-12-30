"""쇼핑몰 데이터 모델 정의. 이 파일을 고친 뒤 build.py를 실행하면
ERD 이미지, DDL, 테이블 정의서가 함께 갱신된다."""

# 컬럼: (물리명, 논리명, 타입, NULL허용, 키, 기본값/옵션)
# 키: PK, FK, PF(PK이면서 FK), UQ, FU(FK이면서 UNIQUE)
T = {
 "member": ("회원", [
  ("member_id", "회원번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("email", "이메일", "VARCHAR(100)", 0, "UQ", ""),
  ("password_hash", "비밀번호", "VARCHAR(255)", 0, "", ""),
  ("name", "이름", "VARCHAR(50)", 0, "", ""),
  ("phone", "연락처", "VARCHAR(20)", 0, "", ""),
  ("status", "회원상태", "VARCHAR(20)", 0, "", "DEFAULT 'ACTIVE'"),
  ("created_at", "가입일시", "DATETIME", 0, "", "DEFAULT CURRENT_TIMESTAMP"),
 ]),
 "address": ("배송지", [
  ("address_id", "배송지번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("member_id", "회원번호", "BIGINT", 0, "FK", ""),
  ("recipient_name", "수령인", "VARCHAR(50)", 0, "", ""),
  ("phone", "연락처", "VARCHAR(20)", 0, "", ""),
  ("zipcode", "우편번호", "CHAR(5)", 0, "", ""),
  ("address1", "기본주소", "VARCHAR(200)", 0, "", ""),
  ("address2", "상세주소", "VARCHAR(200)", 1, "", ""),
  ("is_default", "기본배송지여부", "BOOLEAN", 0, "", "DEFAULT FALSE"),
 ]),
 "category": ("카테고리", [
  ("category_id", "카테고리번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("parent_id", "상위카테고리번호", "BIGINT", 1, "FK", ""),
  ("name", "카테고리명", "VARCHAR(50)", 0, "", ""),
  ("sort_order", "정렬순서", "INT", 0, "", "DEFAULT 0"),
 ]),
 "product": ("상품", [
  ("product_id", "상품번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("category_id", "카테고리번호", "BIGINT", 0, "FK", ""),
  ("name", "상품명", "VARCHAR(200)", 0, "", ""),
  ("price", "판매가", "INT", 0, "", ""),
  ("stock_qty", "재고수량", "INT", 0, "", "DEFAULT 0"),
  ("description", "상품설명", "TEXT", 1, "", ""),
  ("status", "판매상태", "VARCHAR(20)", 0, "", "DEFAULT 'ON_SALE'"),
  ("created_at", "등록일시", "DATETIME", 0, "", "DEFAULT CURRENT_TIMESTAMP"),
 ]),
 "cart_item": ("장바구니상품", [
  ("member_id", "회원번호", "BIGINT", 0, "PF", ""),
  ("product_id", "상품번호", "BIGINT", 0, "PF", ""),
  ("quantity", "수량", "INT", 0, "", "DEFAULT 1"),
  ("created_at", "담은일시", "DATETIME", 0, "", "DEFAULT CURRENT_TIMESTAMP"),
 ]),
 "orders": ("주문", [
  ("order_id", "주문번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("member_id", "회원번호", "BIGINT", 0, "FK", ""),
  ("status", "주문상태", "VARCHAR(20)", 0, "", "DEFAULT 'PENDING'"),
  ("total_amount", "총주문금액", "INT", 0, "", ""),
  ("recipient_name", "수령인", "VARCHAR(50)", 0, "", ""),
  ("phone", "수령인연락처", "VARCHAR(20)", 0, "", ""),
  ("zipcode", "우편번호", "CHAR(5)", 0, "", ""),
  ("address1", "기본주소", "VARCHAR(200)", 0, "", ""),
  ("address2", "상세주소", "VARCHAR(200)", 1, "", ""),
  ("ordered_at", "주문일시", "DATETIME", 0, "", "DEFAULT CURRENT_TIMESTAMP"),
 ]),
 "order_item": ("주문상품", [
  ("order_id", "주문번호", "BIGINT", 0, "PF", ""),
  ("product_id", "상품번호", "BIGINT", 0, "PF", ""),
  ("product_name", "주문당시상품명", "VARCHAR(200)", 0, "", ""),
  ("unit_price", "주문당시단가", "INT", 0, "", ""),
  ("quantity", "주문수량", "INT", 0, "", ""),
 ]),
 "payment": ("결제", [
  ("payment_id", "결제번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("order_id", "주문번호", "BIGINT", 0, "FU", ""),
  ("method", "결제수단", "VARCHAR(20)", 0, "", ""),
  ("amount", "결제금액", "INT", 0, "", ""),
  ("status", "결제상태", "VARCHAR(20)", 0, "", "DEFAULT 'READY'"),
  ("paid_at", "결제일시", "DATETIME", 1, "", ""),
 ]),
 "delivery": ("배송", [
  ("delivery_id", "배송번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("order_id", "주문번호", "BIGINT", 0, "FU", ""),
  ("courier", "택배사", "VARCHAR(50)", 1, "", ""),
  ("tracking_no", "운송장번호", "VARCHAR(50)", 1, "", ""),
  ("status", "배송상태", "VARCHAR(20)", 0, "", "DEFAULT 'READY'"),
  ("shipped_at", "출고일시", "DATETIME", 1, "", ""),
  ("delivered_at", "배송완료일시", "DATETIME", 1, "", ""),
 ]),
 "review": ("리뷰", [
  ("review_id", "리뷰번호", "BIGINT", 0, "PK", "AUTO_INCREMENT"),
  ("order_id", "주문번호", "BIGINT", 0, "FU", ""),
  ("product_id", "상품번호", "BIGINT", 0, "FU", ""),
  ("rating", "별점", "TINYINT", 0, "", ""),
  ("content", "리뷰내용", "TEXT", 0, "", ""),
  ("created_at", "작성일시", "DATETIME", 0, "", "DEFAULT CURRENT_TIMESTAMP"),
 ]),
}
# 물리 설계에서 추가한(반정규화) 컬럼: 논리 ERD에는 그리지 않는다
PHYSICAL_ONLY = {("orders", "total_amount")}

# (자식, 자식컬럼들, 부모, 부모컬럼들, 옵션)
FK = [
 ("address", ["member_id"], "member", ["member_id"], ""),
 ("category", ["parent_id"], "category", ["category_id"], ""),
 ("product", ["category_id"], "category", ["category_id"], ""),
 ("cart_item", ["member_id"], "member", ["member_id"], "ON DELETE CASCADE"),
 ("cart_item", ["product_id"], "product", ["product_id"], "ON DELETE CASCADE"),
 ("orders", ["member_id"], "member", ["member_id"], ""),
 ("order_item", ["order_id"], "orders", ["order_id"], ""),
 ("order_item", ["product_id"], "product", ["product_id"], ""),
 ("payment", ["order_id"], "orders", ["order_id"], ""),
 ("delivery", ["order_id"], "orders", ["order_id"], ""),
 ("review", ["order_id", "product_id"], "order_item", ["order_id", "product_id"], ""),
]
UQ = {"member": [["email"]], "payment": [["order_id"]], "delivery": [["order_id"]],
      "review": [["order_id", "product_id"]]}
CK = {"product": [("price", "price >= 0"), ("stock", "stock_qty >= 0")],
      "cart_item": [("qty", "quantity > 0")],
      "orders": [("total", "total_amount >= 0")],
      "order_item": [("price", "unit_price >= 0"), ("qty", "quantity > 0")],
      "payment": [("amount", "amount >= 0")],
      "review": [("rating", "rating BETWEEN 1 AND 5")]}
IX = [("idx_product_category", "product", "category_id, status, created_at", "카테고리별 판매중 상품을 최신순으로 조회"),
      ("idx_orders_member", "orders", "member_id, ordered_at", "내 주문 목록을 최신순으로 조회")]
