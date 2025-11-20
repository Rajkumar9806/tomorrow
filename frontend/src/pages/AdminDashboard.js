import { useState, useEffect, useContext } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { API, AuthContext } from "@/App";
import Navbar from "@/components/Navbar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Plus, Edit, Trash2, Package } from "lucide-react";
import { toast } from "sonner";

const AdminDashboard = () => {
  const navigate = useNavigate();
  const { user } = useContext(AuthContext);
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showProductDialog, setShowProductDialog] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null);
  const [productForm, setProductForm] = useState({
    name: "",
    description: "",
    price: "",
    category: "tshirts",
    sizes: "S,M,L,XL",
    colors: "Black,White,Navy",
    images: "",
    stock: "",
    featured: false,
    tags: ""
  });

  useEffect(() => {
    if (!user || !user.is_admin) {
      navigate("/");
      return;
    }
    loadData();
  }, [user]);

  const loadData = async () => {
    try {
      const token = localStorage.getItem("token");
      const [productsRes, ordersRes] = await Promise.all([
        axios.get(`${API}/products`),
        axios.get(`${API}/admin/orders`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      setProducts(productsRes.data);
      setOrders(ordersRes.data);
    } catch (error) {
      console.error("Error loading data:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveProduct = async (e) => {
    e.preventDefault();
    
    try {
      const token = localStorage.getItem("token");
      const productData = {
        name: productForm.name,
        description: productForm.description,
        price: parseFloat(productForm.price),
        category: productForm.category,
        sizes: productForm.sizes.split(",").map(s => s.trim()),
        colors: productForm.colors.split(",").map(c => c.trim()),
        images: productForm.images.split(",").map(i => i.trim()),
        stock: productForm.stock ? JSON.parse(productForm.stock) : {},
        featured: productForm.featured,
        tags: productForm.tags ? productForm.tags.split(",").map(t => t.trim()) : []
      };

      if (editingProduct) {
        await axios.put(`${API}/products/${editingProduct.id}`, productData, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success("Product updated");
      } else {
        await axios.post(`${API}/products`, productData, {
          headers: { Authorization: `Bearer ${token}` }
        });
        toast.success("Product created");
      }

      setShowProductDialog(false);
      setEditingProduct(null);
      setProductForm({
        name: "",
        description: "",
        price: "",
        category: "tshirts",
        sizes: "S,M,L,XL",
        colors: "Black,White,Navy",
        images: "",
        stock: "",
        featured: false,
        tags: ""
      });
      loadData();
    } catch (error) {
      toast.error("Failed to save product");
    }
  };

  const handleEditProduct = (product) => {
    setEditingProduct(product);
    setProductForm({
      name: product.name,
      description: product.description,
      price: product.price.toString(),
      category: product.category,
      sizes: product.sizes.join(","),
      colors: product.colors.join(","),
      images: product.images.join(","),
      stock: JSON.stringify(product.stock),
      featured: product.featured,
      tags: product.tags.join(",")
    });
    setShowProductDialog(true);
  };

  const handleDeleteProduct = async (productId) => {
    if (!window.confirm("Are you sure you want to delete this product?")) return;
    
    try {
      const token = localStorage.getItem("token");
      await axios.delete(`${API}/products/${productId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success("Product deleted");
      loadData();
    } catch (error) {
      toast.error("Failed to delete product");
    }
  };

  const handleUpdateOrderStatus = async (orderId, status) => {
    try {
      const token = localStorage.getItem("token");
      await axios.put(`${API}/admin/orders/${orderId}/status`, 
        { order_status: status },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success("Order status updated");
      loadData();
    } catch (error) {
      toast.error("Failed to update order status");
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-white">
        <Navbar />
        <div className="flex justify-center items-center py-20">
          <div className="spinner" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white">
      <Navbar />
      
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-4xl font-bold" style={{ fontFamily: 'Playfair Display, serif' }}>Admin Dashboard</h1>
        </div>

        <Tabs defaultValue="products" className="space-y-6">
          <TabsList>
            <TabsTrigger data-testid="products-tab" value="products">Products</TabsTrigger>
            <TabsTrigger data-testid="orders-tab" value="orders">Orders</TabsTrigger>
          </TabsList>

          <TabsContent value="products">
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-bold">Manage Products</h2>
              <Button
                data-testid="add-product-btn"
                onClick={() => setShowProductDialog(true)}
                className="bg-black text-white hover:bg-gray-800 rounded-full"
              >
                <Plus className="mr-2 h-4 w-4" />
                Add Product
              </Button>
            </div>

            <div data-testid="products-list" className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {products.map((product) => (
                <div key={product.id} className="border rounded-lg p-4">
                  <div className="aspect-square bg-gray-100 rounded-lg overflow-hidden mb-4">
                    <img src={product.images[0]} alt={product.name} className="w-full h-full object-cover" />
                  </div>
                  <h3 className="font-semibold mb-2">{product.name}</h3>
                  <p className="text-sm text-gray-600 mb-2">₹{product.price}</p>
                  <div className="flex gap-2">
                    <Button
                      onClick={() => handleEditProduct(product)}
                      variant="outline"
                      size="sm"
                      className="flex-1"
                    >
                      <Edit className="h-4 w-4 mr-1" />
                      Edit
                    </Button>
                    <Button
                      onClick={() => handleDeleteProduct(product.id)}
                      variant="outline"
                      size="sm"
                      className="text-red-500 hover:text-red-700"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="orders">
            <h2 className="text-2xl font-bold mb-6">Manage Orders</h2>
            
            {orders.length === 0 ? (
              <div className="text-center py-20 border rounded-lg">
                <Package className="h-24 w-24 mx-auto mb-4 text-gray-300" />
                <p className="text-xl text-gray-600">No orders yet</p>
              </div>
            ) : (
              <div data-testid="orders-list" className="space-y-4">
                {orders.map((order) => (
                  <div key={order.id} className="border rounded-lg p-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                      <div>
                        <p className="text-sm text-gray-600">Order ID: {order.id.slice(0, 8)}</p>
                        <p className="text-sm text-gray-600">Date: {new Date(order.created_at).toLocaleDateString()}</p>
                        <p className="text-sm text-gray-600">Total: ₹{order.total_amount.toLocaleString()}</p>
                      </div>
                      <div>
                        <p className="text-sm text-gray-600 mb-2">Update Status:</p>
                        <select
                          value={order.order_status}
                          onChange={(e) => handleUpdateOrderStatus(order.id, e.target.value)}
                          className="border rounded px-3 py-2 w-full"
                        >
                          <option value="processing">Processing</option>
                          <option value="confirmed">Confirmed</option>
                          <option value="shipped">Shipped</option>
                          <option value="delivered">Delivered</option>
                          <option value="cancelled">Cancelled</option>
                        </select>
                      </div>
                    </div>
                    
                    <div className="text-sm">
                      <p className="font-semibold mb-2">Items:</p>
                      {order.items.map((item, idx) => (
                        <p key={idx} className="text-gray-600">
                          {item.name} ({item.size}, {item.color}) x {item.quantity}
                        </p>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>

      {/* Product Dialog */}
      <Dialog open={showProductDialog} onOpenChange={setShowProductDialog}>
        <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{editingProduct ? "Edit Product" : "Add New Product"}</DialogTitle>
          </DialogHeader>
          
          <form onSubmit={handleSaveProduct} className="space-y-4">
            <div>
              <Label>Name *</Label>
              <Input
                required
                value={productForm.name}
                onChange={(e) => setProductForm({...productForm, name: e.target.value})}
              />
            </div>
            
            <div>
              <Label>Description *</Label>
              <Textarea
                required
                value={productForm.description}
                onChange={(e) => setProductForm({...productForm, description: e.target.value})}
              />
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label>Price (₹) *</Label>
                <Input
                  type="number"
                  step="0.01"
                  required
                  value={productForm.price}
                  onChange={(e) => setProductForm({...productForm, price: e.target.value})}
                />
              </div>
              
              <div>
                <Label>Category *</Label>
                <select
                  value={productForm.category}
                  onChange={(e) => setProductForm({...productForm, category: e.target.value})}
                  className="w-full border rounded px-3 py-2"
                >
                  <option value="tshirts">T-Shirts</option>
                  <option value="shirts">Shirts</option>
                  <option value="jeans">Jeans</option>
                  <option value="jackets">Jackets</option>
                  <option value="hoodies">Hoodies</option>
                  <option value="accessories">Accessories</option>
                </select>
              </div>
            </div>
            
            <div>
              <Label>Sizes (comma-separated) *</Label>
              <Input
                required
                placeholder="S,M,L,XL"
                value={productForm.sizes}
                onChange={(e) => setProductForm({...productForm, sizes: e.target.value})}
              />
            </div>
            
            <div>
              <Label>Colors (comma-separated) *</Label>
              <Input
                required
                placeholder="Black,White,Navy"
                value={productForm.colors}
                onChange={(e) => setProductForm({...productForm, colors: e.target.value})}
              />
            </div>
            
            <div>
              <Label>Image URLs (comma-separated) *</Label>
              <Textarea
                required
                placeholder="https://...,https://..."
                value={productForm.images}
                onChange={(e) => setProductForm({...productForm, images: e.target.value})}
              />
            </div>
            
            <div>
              <Label>Stock (JSON format)</Label>
              <Textarea
                placeholder='{"M-Black": 10, "L-White": 5}'
                value={productForm.stock}
                onChange={(e) => setProductForm({...productForm, stock: e.target.value})}
              />
            </div>
            
            <div>
              <Label>Tags (comma-separated)</Label>
              <Input
                placeholder="premium,casual,bestseller"
                value={productForm.tags}
                onChange={(e) => setProductForm({...productForm, tags: e.target.value})}
              />
            </div>
            
            <div className="flex items-center space-x-2">
              <input
                type="checkbox"
                id="featured"
                checked={productForm.featured}
                onChange={(e) => setProductForm({...productForm, featured: e.target.checked})}
              />
              <Label htmlFor="featured">Featured Product</Label>
            </div>
            
            <div className="flex gap-4">
              <Button type="submit" className="flex-1 bg-black text-white hover:bg-gray-800">
                {editingProduct ? "Update" : "Create"} Product
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setShowProductDialog(false);
                  setEditingProduct(null);
                }}
              >
                Cancel
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;