import { useContext, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { AuthContext } from "@/App";
import { Button } from "@/components/ui/button";
import { ShoppingCart, Heart, User, Menu, X, LogOut } from "lucide-react";
import AuthDialog from "@/components/AuthDialog";
import { Sheet, SheetContent, SheetTrigger } from "@/components/ui/sheet";

const Navbar = () => {
  const navigate = useNavigate();
  const { user, logout } = useContext(AuthContext);
  const [showAuth, setShowAuth] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate("/");
  };

  return (
    <>
      <nav className="sticky top-0 z-50 bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link to="/" className="flex items-center">
              <h1 className="text-2xl font-bold" style={{ fontFamily: 'Playfair Display, serif' }}>Tomorrow</h1>
            </Link>

            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center space-x-8">
              <Link to="/products" className="text-sm font-medium hover:text-gray-600 transition-colors">
                Shop
              </Link>
              <Link to="/products?category=tshirts" className="text-sm font-medium hover:text-gray-600 transition-colors">
                T-Shirts
              </Link>
              <Link to="/products?category=shirts" className="text-sm font-medium hover:text-gray-600 transition-colors">
                Shirts
              </Link>
              <Link to="/products?category=jeans" className="text-sm font-medium hover:text-gray-600 transition-colors">
                Jeans
              </Link>
            </div>

            {/* Right Actions */}
            <div className="flex items-center space-x-4">
              {user && (
                <button
                  data-testid="wishlist-btn"
                  onClick={() => navigate("/wishlist")}
                  className="hidden md:block p-2 hover:bg-gray-100 rounded-full transition-colors"
                >
                  <Heart className="h-5 w-5" />
                </button>
              )}
              
              <button
                data-testid="cart-btn"
                onClick={() => navigate("/cart")}
                className="p-2 hover:bg-gray-100 rounded-full transition-colors"
              >
                <ShoppingCart className="h-5 w-5" />
              </button>

              {user ? (
                <div className="hidden md:flex items-center space-x-2">
                  <Button
                    data-testid="user-dashboard-btn"
                    onClick={() => navigate(user.is_admin ? "/admin" : "/dashboard")}
                    variant="ghost"
                    size="sm"
                    className="flex items-center space-x-2"
                  >
                    <User className="h-4 w-4" />
                    <span>{user.name}</span>
                  </Button>
                  <Button
                    data-testid="logout-btn"
                    onClick={handleLogout}
                    variant="ghost"
                    size="sm"
                  >
                    <LogOut className="h-4 w-4" />
                  </Button>
                </div>
              ) : (
                <Button
                  data-testid="login-btn"
                  onClick={() => setShowAuth(true)}
                  className="hidden md:block bg-black text-white hover:bg-gray-800 rounded-full px-6"
                >
                  Login
                </Button>
              )}

              {/* Mobile menu button */}
              <Sheet open={mobileMenuOpen} onOpenChange={setMobileMenuOpen}>
                <SheetTrigger asChild>
                  <button className="md:hidden p-2">
                    <Menu className="h-6 w-6" />
                  </button>
                </SheetTrigger>
                <SheetContent side="right" className="w-[300px]">
                  <div className="flex flex-col space-y-4 mt-8">
                    <Link to="/products" className="text-lg font-medium" onClick={() => setMobileMenuOpen(false)}>
                      Shop
                    </Link>
                    <Link to="/products?category=tshirts" className="text-lg font-medium" onClick={() => setMobileMenuOpen(false)}>
                      T-Shirts
                    </Link>
                    <Link to="/products?category=shirts" className="text-lg font-medium" onClick={() => setMobileMenuOpen(false)}>
                      Shirts
                    </Link>
                    <Link to="/products?category=jeans" className="text-lg font-medium" onClick={() => setMobileMenuOpen(false)}>
                      Jeans
                    </Link>
                    
                    {user && (
                      <Link to="/wishlist" className="text-lg font-medium" onClick={() => setMobileMenuOpen(false)}>
                        Wishlist
                      </Link>
                    )}
                    
                    <div className="border-t pt-4">
                      {user ? (
                        <>
                          <Button
                            onClick={() => {
                              navigate(user.is_admin ? "/admin" : "/dashboard");
                              setMobileMenuOpen(false);
                            }}
                            className="w-full mb-2"
                          >
                            {user.name}
                          </Button>
                          <Button
                            onClick={() => {
                              handleLogout();
                              setMobileMenuOpen(false);
                            }}
                            variant="outline"
                            className="w-full"
                          >
                            Logout
                          </Button>
                        </>
                      ) : (
                        <Button
                          onClick={() => {
                            setShowAuth(true);
                            setMobileMenuOpen(false);
                          }}
                          className="w-full"
                        >
                          Login
                        </Button>
                      )}
                    </div>
                  </div>
                </SheetContent>
              </Sheet>
            </div>
          </div>
        </div>
      </nav>

      <AuthDialog open={showAuth} onOpenChange={setShowAuth} />
    </>
  );
};

export default Navbar;