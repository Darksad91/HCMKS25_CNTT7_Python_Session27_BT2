from abc import ABC, abstractmethod


class BaseProduct(ABC):
    warehouse_name = "Amazon Logistics"
    base_storage_fee = 5000

    def __init__(self, product_code, product_name, **kwargs):
        super().__init__(**kwargs)
        if not self.validate_product_code(product_code):
            raise ValueError(
                "Mã sản phẩm không hợp lệ! Phải gồm đúng 10 ký tự và bắt đầu bằng chữ cái."
            )
        self.product_code = product_code
        self.product_name = product_name
        self.__stock_quantity = 0

    @property
    def stock_quantity(self):
        return self.__stock_quantity

    @property
    def product_name(self):
        return self._product_name

    @product_name.setter
    def product_name(self, value):
        self._product_name = str(value).strip().upper()

    def _increase_stock(self, quantity):
        self.__stock_quantity += quantity

    def _decrease_stock(self, quantity):
        self.__stock_quantity -= quantity

    @abstractmethod
    def import_stock(self, quantity):
        raise NotImplementedError

    @abstractmethod
    def export_stock(self, quantity):
        raise NotImplementedError

    def __add__(self, other):
        if not isinstance(other, BaseProduct):
            return NotImplemented
        return int(self.stock_quantity + other.stock_quantity)

    def __lt__(self, other):
        if not isinstance(other, BaseProduct):
            return NotImplemented
        return self.stock_quantity < other.stock_quantity

    @staticmethod
    def validate_product_code(product_code):
        return (
            isinstance(product_code, str)
            and len(product_code) == 10
            and product_code[0].isalpha()
        )

    @classmethod
    def update_warehouse_name(cls, new_name):
        cls.warehouse_name = new_name

    def __repr__(self):
        return f"{type(self).__name__}({self.product_code} - {self.product_name})"


class ColdStorageProduct(BaseProduct):
    COOLING_RATE_PER_UNIT = 3000
    SPOILAGE_RATE = 0.05

    def __init__(self, required_temperature, **kwargs):
        super().__init__(**kwargs)
        self.required_temperature = required_temperature

    def import_stock(self, quantity):
        if quantity <= 0:
            raise ValueError("Số lượng nhập phải lớn hơn 0.")
        self._increase_stock(quantity)
        return quantity

    def export_stock(self, quantity):
        if quantity <= 0:
            raise ValueError("Số lượng xuất phải lớn hơn 0.")
        spoilage = quantity * self.SPOILAGE_RATE
        total_deduct = quantity + spoilage
        if total_deduct > self.stock_quantity:
            raise ValueError(
                "Số lượng tồn kho không đủ để xuất (đã tính cả hao hụt bảo quản)."
            )
        self._decrease_stock(total_deduct)
        return (spoilage, total_deduct)

    def apply_cooling_cost(self):
        return self.stock_quantity * self.COOLING_RATE_PER_UNIT


class HazardousProduct(BaseProduct):
    def __init__(self, max_safety_limit, **kwargs):
        super().__init__(**kwargs)
        self.max_safety_limit = max_safety_limit

    def import_stock(self, quantity):
        if quantity <= 0:
            raise ValueError("Số lượng nhập phải lớn hơn 0.")
        if self.stock_quantity + quantity > self.max_safety_limit:
            raise ValueError(
                f"Số lượng nhập vào khiến tồn kho vượt quá hạn mức an toàn cho phép (Tối đa: {self.max_safety_limit})."
            )
        self._increase_stock(quantity)
        return quantity

    def export_stock(self, quantity):
        if quantity <= 0:
            raise ValueError("Số lượng xuất phải lớn hơn 0.")
        if quantity > self.stock_quantity:
            raise ValueError("Số lượng tồn kho không đủ để xuất.")
        self._decrease_stock(quantity)
        return quantity


class HybridPremiumProduct(ColdStorageProduct, HazardousProduct):
    def __init__(self, product_code, product_name, required_temperature, max_safety_limit):
        super().__init__(
            product_code=product_code,
            product_name=product_name,
            required_temperature=required_temperature,
            max_safety_limit=max_safety_limit,
        )

    def import_stock(self, quantity):
        return HazardousProduct.import_stock(self, quantity)

    def export_stock(self, quantity):
        return ColdStorageProduct.export_stock(self, quantity)


class FedExCarrier:
    def ship_package(self, product, quantity):
        product.export_stock(quantity)


class DHLCarrier:
    def ship_package(self, product, quantity):
        product.export_stock(quantity)


def dispatch_to_carrier(carrier_agent, product, quantity):
    carrier_label = type(carrier_agent).__name__
    print(f"[Hệ thống {carrier_label}]: Đang tiếp nhận mã sản phẩm {product.product_code}...")
    try:
        carrier_agent.ship_package(product, quantity)
    except AttributeError:
        print("Đơn vị vận chuyển không hợp lệ hoặc chưa ký kết hợp đồng kỹ thuật.")
        return False
    print("Xác thực đối tác bằng Duck Typing thành công!")
    print(f"Đơn vị vận chuyển đã tiếp nhận đơn hàng số lượng: {quantity} đơn vị.")
    return True


products = []
current_product = None


def register_product():
    global current_product
    print("\n--- CHỌN LOẠI SẢN PHẨM KHỞI TẠO ---")
    print("1. Cold Storage Product (Hàng Đông Lạnh)")
    print("2. Hazardous Product (Hàng Nguy Hiểm)")
    print("3. Hybrid Premium Product (Hàng Lai Cao Cấp)")
    choice = input("Chọn loại sản phẩm (1-3): ").strip()
    if choice not in ("1", "2", "3"):
        print("Lựa chọn không hợp lệ.")
        return
    product_code = input("Nhập mã sản phẩm 10 ký tự: ").strip()
    if not BaseProduct.validate_product_code(product_code):
        print("Mã sản phẩm không hợp lệ! Phải gồm đúng 10 ký tự và bắt đầu bằng chữ cái.")
        return
    product_name = input("Nhập tên sản phẩm: ")
    try:
        if choice == "1":
            temp = float(input("Nhập nhiệt độ bảo quản yêu cầu (độ C): "))
            new_product = ColdStorageProduct(
                required_temperature=temp, product_code=product_code, product_name=product_name
            )
            print("Đăng ký sản phẩm Đông Lạnh thành công!")
        elif choice == "2":
            limit = float(input("Nhập hạn mức lưu trữ an toàn tối đa: "))
            new_product = HazardousProduct(
                max_safety_limit=limit, product_code=product_code, product_name=product_name
            )
            print("Đăng ký sản phẩm Nguy Hiểm thành công!")
        else:
            temp = float(input("Nhập nhiệt độ bảo quản yêu cầu (độ C): "))
            limit = float(input("Nhập hạn mức lưu trữ an toàn tối đa: "))
            new_product = HybridPremiumProduct(
                product_code=product_code,
                product_name=product_name,
                required_temperature=temp,
                max_safety_limit=limit,
            )
            print("Đăng ký sản phẩm Hybrid Premium thành công!")
    except ValueError as e:
        print(f"Đăng ký thất bại: {e}")
        return
    products.append(new_product)
    current_product = new_product
    print(f"Tên sản phẩm: {new_product.product_name}")


def view_product_info():
    if current_product is None:
        print("Chưa có sản phẩm nào được chọn hoặc tạo. Vui lòng dùng chức năng 1 trước.")
        return
    p = current_product
    print("\n--- THÔNG TIN SẢN PHẨM HIỆN TẠI ---")
    print(f"Loại sản phẩm: {type(p).__name__}")
    print(f"Chuỗi kho: {p.warehouse_name}")
    print(f"Mã sản phẩm: {p.product_code}")
    print(f"Tên sản phẩm: {p.product_name}")
    print(f"Số lượng tồn kho: {p.stock_quantity} đơn vị")
    if isinstance(p, ColdStorageProduct):
        print(f"Nhiệt độ yêu cầu: {p.required_temperature} độ C")
    if isinstance(p, HazardousProduct):
        print(f"Hạn mức an toàn tối đa: {p.max_safety_limit} đơn vị")
    print("\n--- THỨ TỰ KẾ THỪA (MRO) ---")
    for i, klass in enumerate(type(p).__mro__, start=1):
        print(f"{i}. {klass.__name__}")


def transaction():
    if current_product is None:
        print("Chưa có sản phẩm nào được chọn.")
        return
    print("\n--- GIAO DỊCH NHẬP / XUẤT KHO ---")
    print("1. Nhập kho")
    print("2. Xuất kho")
    choice = input("Chọn giao dịch (1-2): ").strip()
    try:
        if choice == "1":
            quantity = float(input("Nhập số lượng nhập kho: "))
            current_product.import_stock(quantity)
            print("Nhập kho thành công!")
            print(f"Số lượng tồn kho hiện tại: {current_product.stock_quantity} đơn vị")
        elif choice == "2":
            quantity = float(input("Nhập số lượng cần xuất: "))
            result = current_product.export_stock(quantity)
            print("Xuất kho thành công!")
            if isinstance(result, tuple):
                spoilage, total_deduct = result
                print(f"Số lượng yêu cầu: {quantity} đơn vị")
                print(f"Số lượng hao hụt bảo quản (5%): {spoilage} đơn vị")
                print(f"Tổng số lượng khấu trừ trong kho: {total_deduct} đơn vị")
            else:
                print(f"Số lượng xuất: {result} đơn vị")
            print(f"Số lượng tồn kho hiện tại: {current_product.stock_quantity} đơn vị")
        else:
            print("Lựa chọn không hợp lệ.")
    except ValueError as e:
        print(f"Giao dịch thất bại! {e}")


def check_cooling_cost():
    if current_product is None:
        print("Chưa có sản phẩm nào được chọn.")
        return
    if isinstance(current_product, ColdStorageProduct):
        print("\n--- TÍNH PHÍ BẢO QUẢN ĐÔNG LẠNH ---")
        print(f"Số lượng tồn kho hiện tại: {current_product.stock_quantity} đơn vị")
        print(f"Nhiệt độ yêu cầu: {current_product.required_temperature} độ C")
        cost = current_product.apply_cooling_cost()
        print(f"Chi phí làm lạnh phát sinh trong ngày: +{cost:,.0f} VND")
    else:
        print("Tính năng không hỗ trợ cho loại sản phẩm này (chỉ áp dụng cho hàng đông lạnh).")


def merge_and_compare():
    if current_product is None:
        print("Chưa có sản phẩm nào được chọn.")
        return
    others = [p for p in products if p is not current_product]
    if not others:
        print("Không có sản phẩm nào khác trong hệ thống để so sánh.")
        return
    print("\n--- ĐỒNG BỘ & SO SÁNH TỒN KHO (OPERATOR OVERLOADING) ---")
    print(
        f"Sản phẩm hiện tại (A): {current_product.product_name} (Tồn kho: {current_product.stock_quantity} đơn vị)"
    )
    print("Danh sách sản phẩm khác:")
    for i, p in enumerate(others, start=1):
        print(f"{i}. {p.product_code} ({p.product_name} - Tồn kho: {p.stock_quantity} đơn vị)")
    try:
        idx = int(input("Chọn sản phẩm đối ứng (B) theo số thứ tự: ")) - 1
        if idx < 0:
            raise IndexError
        product_b = others[idx]
    except (ValueError, IndexError):
        print("Lựa chọn không hợp lệ.")
        return
    is_less = current_product < product_b
    total = current_product + product_b
    relation = "ÍT HƠN" if is_less else "KHÔNG ÍT HƠN"
    print(f"[Kết quả So sánh (__lt__)]: Tồn kho sản phẩm A {relation} tồn kho sản phẩm B.")
    print(
        f"[Kết quả Tổng hợp (__add__)]: Tổng số lượng tồn kho của cả 2 mã sản phẩm là: {total} đơn vị."
    )


def carrier_dispatch_menu():
    if current_product is None:
        print("Chưa có sản phẩm nào được chọn.")
        return
    print("\n--- ĐIỀU PHỐI ĐƠN VỊ VẬN CHUYỂN NGOÀI ---")
    print("1. Vận chuyển qua đối tác FedEx")
    print("2. Vận chuyển qua đối tác DHL")
    print("3. Vận chuyển qua đối tác KHÔNG hợp lệ (demo Bẫy 4)")
    choice = input("Chọn đối tác vận chuyển (1-3): ").strip()
    try:
        quantity = float(input("Nhập số lượng hàng hóa bàn giao: "))
    except ValueError:
        print("Số lượng không hợp lệ.")
        return
    if choice == "1":
        carrier_agent = FedExCarrier()
    elif choice == "2":
        carrier_agent = DHLCarrier()
    elif choice == "3":
        carrier_agent = object()
    else:
        print("Lựa chọn không hợp lệ.")
        return
    try:
        success = dispatch_to_carrier(carrier_agent, current_product, quantity)
        if success:
            print(f"Số lượng tồn kho cập nhật: {current_product.stock_quantity} đơn vị.")
    except ValueError as e:
        print(f"Giao dịch vận chuyển thất bại! {e}")


def main():
    print("===== AMAZON INVENTORY SIMULATOR PRO =====")
    while True:
        print("\n1. Đăng ký mã hàng hóa mới (Chọn loại sản phẩm)")
        print("2. Xem thông tin & Kiểm tra thứ tự kế thừa (MRO)")
        print("3. Giao dịch Nhập / Xuất kho (Đa hình)")
        print("4. Kiểm tra điều kiện bảo quản / Tính chi phí phụ trội")
        print("5. Kiểm tra tính năng gộp lô hàng & So sánh tồn kho (Overloading)")
        print("6. Điều phối vận chuyển qua Đối tác thứ ba (Duck Typing)")
        print("7. Thoát chương trình")
        print("==========================================")
        choice = input("Chọn chức năng (1-7): ").strip()
        if choice == "1":
            register_product()
        elif choice == "2":
            view_product_info()
        elif choice == "3":
            transaction()
        elif choice == "4":
            check_cooling_cost()
        elif choice == "5":
            merge_and_compare()
        elif choice == "6":
            carrier_dispatch_menu()
        elif choice == "7":
            print("Cảm ơn đã sử dụng hệ thống Amazon Inventory Simulator Pro!")
            break
        else:
            print("Lựa chọn không hợp lệ. Vui lòng chọn từ 1-7.")


if __name__ == "__main__":
    main()